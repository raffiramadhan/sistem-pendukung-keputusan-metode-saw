document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.stat-value').forEach(el => {
    const val = parseFloat(el.textContent);
    if (!isNaN(val) && val > 0) {
      let start = 0;
      const step = val / 20;
      const interval = setInterval(() => {
        start += step;
        if (start >= val) { el.textContent = Number.isInteger(val) ? val : val.toFixed(4); clearInterval(interval); }
        else { el.textContent = Number.isInteger(val) ? Math.floor(start) : start.toFixed(4); }
      }, 30);
    }
  });
});