from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timezone, timedelta

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///spk.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'spk-saw-secret-2024'

db = SQLAlchemy(app)

WIB = timezone(timedelta(hours=7))

# ─── LOGIN ───────────────────────────────────────────────
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Silakan login terlebih dahulu.'

ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD_HASH = generate_password_hash('admin123')

class AdminUser(UserMixin):
    def __init__(self):
        self.id = 'admin'

@login_manager.user_loader
def load_user(user_id):
    if user_id == 'admin':
        return AdminUser()
    return None

# ─── MODELS ───────────────────────────────────────────────
class Kriteria(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    kode = db.Column(db.String(10), unique=True, nullable=False)
    nama = db.Column(db.String(100), nullable=False)
    bobot = db.Column(db.Float, nullable=False)
    tipe = db.Column(db.String(10), nullable=False)

class Alternatif(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), nullable=False)
    asal_sekolah = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(WIB))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(WIB))
    nilai = db.relationship('Nilai', backref='alternatif', cascade='all, delete-orphan')

class Nilai(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    alternatif_id = db.Column(db.Integer, db.ForeignKey('alternatif.id'), nullable=False)
    kriteria_id = db.Column(db.Integer, db.ForeignKey('kriteria.id'), nullable=False)
    nilai = db.Column(db.Float, nullable=False)
    kriteria = db.relationship('Kriteria')

class HasilSAW(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    alternatif_id = db.Column(db.Integer, db.ForeignKey('alternatif.id'), nullable=False)
    skor = db.Column(db.Float, nullable=False)
    ranking = db.Column(db.Integer, nullable=False)
    diterima = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(WIB))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(WIB))
    alternatif = db.relationship('Alternatif')

# ─── ROUTES ───────────────────────────────────────────────
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username == ADMIN_USERNAME and check_password_hash(ADMIN_PASSWORD_HASH, password):
            login_user(AdminUser())
            return redirect(url_for('index'))
        else:
            return render_template('login.html', error='Username atau password salah!')
    return render_template('login.html', error=None)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/')
@login_required
def index():
    total_alternatif = Alternatif.query.count()
    total_kriteria = Kriteria.query.count()
    hasil = HasilSAW.query.order_by(HasilSAW.ranking).limit(5).all()
    diterima = HasilSAW.query.filter_by(diterima=True).count()
    last_calculated = HasilSAW.query.order_by(HasilSAW.created_at.desc()).first()
    return render_template('index.html',
        total_alternatif=total_alternatif,
        total_kriteria=total_kriteria,
        top_hasil=hasil,
        total_diterima=diterima,
        last_calculated=last_calculated
    )

@app.route('/kriteria')
@login_required
def kriteria():
    data = Kriteria.query.all()
    total_bobot = sum(k.bobot for k in data)
    return render_template('kriteria.html', kriteria=data, total_bobot=total_bobot)

@app.route('/kriteria/add', methods=['POST'])
@login_required
def add_kriteria():
    data = request.get_json()
    k = Kriteria(
        kode=data['kode'],
        nama=data['nama'],
        bobot=float(data['bobot']),
        tipe=data['tipe']
    )
    db.session.add(k)
    db.session.commit()
    return jsonify({'success': True, 'id': k.id})

@app.route('/kriteria/edit/<int:id>', methods=['PUT'])
@login_required
def edit_kriteria(id):
    k = Kriteria.query.get_or_404(id)
    data = request.get_json()
    k.kode = data['kode']
    k.nama = data['nama']
    k.bobot = float(data['bobot'])
    k.tipe = data['tipe']
    db.session.commit()
    return jsonify({'success': True})

@app.route('/kriteria/delete/<int:id>', methods=['DELETE'])
@login_required
def delete_kriteria(id):
    k = Kriteria.query.get_or_404(id)
    db.session.delete(k)
    db.session.commit()
    return jsonify({'success': True})

@app.route('/alternatif')
@login_required
def alternatif():
    data = Alternatif.query.order_by(Alternatif.created_at.desc()).all()
    kriteria = Kriteria.query.all()
    return render_template('alternatif.html', alternatif=data, kriteria=kriteria)

@app.route('/alternatif/add', methods=['POST'])
@login_required
def add_alternatif():
    data = request.get_json()
    a = Alternatif(nama=data['nama'], asal_sekolah=data.get('asal_sekolah', ''))
    db.session.add(a)
    db.session.flush()
    for kriteria_id, nilai in data['nilai'].items():
        n = Nilai(alternatif_id=a.id, kriteria_id=int(kriteria_id), nilai=float(nilai))
        db.session.add(n)
    db.session.commit()
    return jsonify({'success': True, 'id': a.id})

@app.route('/alternatif/delete/<int:id>', methods=['DELETE'])
@login_required
def delete_alternatif(id):
    a = Alternatif.query.get_or_404(id)
    db.session.delete(a)
    db.session.commit()
    return jsonify({'success': True})

@app.route('/alternatif/get/<int:id>')
@login_required
def get_alternatif(id):
    a = Alternatif.query.get_or_404(id)
    nilai_dict = {str(n.kriteria_id): n.nilai for n in a.nilai}
    return jsonify({
        'id': a.id,
        'nama': a.nama,
        'asal_sekolah': a.asal_sekolah,
        'nilai': nilai_dict
    })

@app.route('/alternatif/edit/<int:id>', methods=['PUT'])
@login_required
def edit_alternatif(id):
    a = Alternatif.query.get_or_404(id)
    data = request.get_json()
    a.nama = data['nama']
    a.asal_sekolah = data.get('asal_sekolah', '')
    Nilai.query.filter_by(alternatif_id=a.id).delete()
    for kriteria_id, nilai in data['nilai'].items():
        n = Nilai(alternatif_id=a.id, kriteria_id=int(kriteria_id), nilai=float(nilai))
        db.session.add(n)
    db.session.commit()
    return jsonify({'success': True})

@app.route('/hitung', methods=['POST'])
@login_required
def hitung():
    alternatif_list = Alternatif.query.all()
    kriteria_list = Kriteria.query.all()

    if not alternatif_list or not kriteria_list:
        return jsonify({'success': False, 'message': 'Data tidak lengkap'})

    # Tahap 1: Membangun Matriks Keputusan
    matrix = {}
    for a in alternatif_list:
        matrix[a.id] = {}
        for k in kriteria_list:
            n = Nilai.query.filter_by(alternatif_id=a.id, kriteria_id=k.id).first()
            matrix[a.id][k.id] = n.nilai if n else 0

    # Tahap 2: Normalisasi
    normalized = {}
    for a in alternatif_list:
        normalized[a.id] = {}

    for k in kriteria_list:
        col_vals = [matrix[a.id][k.id] for a in alternatif_list]
        if k.tipe == 'benefit':
            max_val = max(col_vals) if max(col_vals) != 0 else 1
            for a in alternatif_list:
                normalized[a.id][k.id] = matrix[a.id][k.id] / max_val
        else:
            min_val = min(col_vals) if min(col_vals) != 0 else 1
            for a in alternatif_list:
                normalized[a.id][k.id] = min_val / matrix[a.id][k.id] if matrix[a.id][k.id] != 0 else 0

    # Tahap 3: Hitung Skor SAW
    scores = {}
    for a in alternatif_list:
        skor = sum(normalized[a.id][k.id] * k.bobot for k in kriteria_list)
        scores[a.id] = round(skor, 4)

    # Tahap 4: Ranking
    sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)

    HasilSAW.query.delete()

    # Tahap 5: Simpan dan Tampilkan Hasil
    hasil_list = []
    for rank, (alt_id, skor) in enumerate(sorted_scores, 1):
        diterima = rank <= 3
        h = HasilSAW(alternatif_id=alt_id, skor=skor, ranking=rank, diterima=diterima)
        db.session.add(h)
        a = Alternatif.query.get(alt_id)
        hasil_list.append({
            'ranking': rank,
            'nama': a.nama,
            'asal_sekolah': a.asal_sekolah,
            'skor': skor,
            'diterima': diterima,
            'nilai_normalized': {k.kode: round(normalized[alt_id][k.id], 4) for k in kriteria_list}
        })

    db.session.commit()
    return jsonify({'success': True, 'hasil': hasil_list})

@app.route('/hasil')
@login_required
def hasil():
    hasil = HasilSAW.query.order_by(HasilSAW.ranking).all()
    kriteria = Kriteria.query.all()
    return render_template('hasil.html', hasil=hasil, kriteria=kriteria)

@app.route('/api/dashboard-stats')
@login_required
def dashboard_stats():
    return jsonify({
        'total_alternatif': Alternatif.query.count(),
        'total_kriteria': Kriteria.query.count(),
        'total_diterima': HasilSAW.query.filter_by(diterima=True).count(),
        'sudah_dihitung': HasilSAW.query.count() > 0
    })

@app.route('/api/kriteria-list')
@login_required
def kriteria_list():
    data = Kriteria.query.all()
    return jsonify([{
        'kode': k.kode,
        'nama': k.nama,
        'bobot': int(k.bobot * 100)
    } for k in data])

# ─── INIT DB ──────────────────────────────────────────────
def init_db():
    with app.app_context():
        db.create_all()
        if Kriteria.query.count() == 0:
            default_kriteria = [
                Kriteria(kode='C1', nama='Nilai Rata-rata Rapor', bobot=0.30, tipe='benefit'),
                Kriteria(kode='C2', nama='Nilai Ujian Masuk', bobot=0.35, tipe='benefit'),
                Kriteria(kode='C3', nama='Nilai Ujian Nasional', bobot=0.20, tipe='benefit'),
                Kriteria(kode='C4', nama='Prestasi / Ekstrakurikuler', bobot=0.15, tipe='benefit'),
            ]
            db.session.bulk_save_objects(default_kriteria)
            db.session.commit()

if __name__ == '__main__':
    init_db()
    app.run(debug=True)