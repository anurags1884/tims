document.addEventListener('DOMContentLoaded', function () {
  // ---- Mobile sidebar toggle ----
  const toggleBtn = document.querySelector('.sidebar-toggle');
  const sidebar = document.querySelector('.sidebar');
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', () => sidebar.classList.toggle('show'));
    document.addEventListener('click', (e) => {
      if (window.innerWidth <= 991 && sidebar.classList.contains('show') &&
          !sidebar.contains(e.target) && !toggleBtn.contains(e.target)) {
        sidebar.classList.remove('show');
      }
    });
  }

  // ---- Live table search: any input with [data-table-search] filters rows in the target table ----
  document.querySelectorAll('[data-table-search]').forEach((input) => {
    const table = document.querySelector(input.getAttribute('data-table-search'));
    if (!table) return;
    input.addEventListener('keyup', () => {
      const term = input.value.toLowerCase();
      table.querySelectorAll('tbody tr').forEach((row) => {
        row.style.display = row.textContent.toLowerCase().includes(term) ? '' : 'none';
      });
    });
  });

  // ---- Auto-dismiss flash alerts ----
  document.querySelectorAll('.alert[data-auto-dismiss]').forEach((alert) => {
    setTimeout(() => {
      alert.classList.remove('show');
      alert.classList.add('fade');
      setTimeout(() => alert.remove(), 300);
    }, 4500);
  });

  // ---- Confirm-before-submit for destructive actions ----
  document.querySelectorAll('[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (e) => {
      if (!confirm(form.getAttribute('data-confirm'))) {
        e.preventDefault();
      }
    });
  });
});
