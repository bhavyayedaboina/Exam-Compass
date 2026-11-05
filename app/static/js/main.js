// Main Exam Compass Utilities & Global Interactivity
document.addEventListener('DOMContentLoaded', () => {
  // Mobile Nav Toggle
  const mobileToggle = document.getElementById('mobileToggle');
  const navLinks = document.getElementById('navLinks');
  if (mobileToggle && navLinks) {
    mobileToggle.addEventListener('click', () => {
      navLinks.classList.toggle('active');
    });
  }

  // Auto-dismiss alerts after 5 seconds
  const alerts = document.querySelectorAll('.alert');
  alerts.forEach(alert => {
    setTimeout(() => {
      alert.style.opacity = '0';
      alert.style.transition = 'opacity 0.5s ease';
      setTimeout(() => alert.remove(), 500);
    }, 6000);
  });

  // Global handler for save/bookmark exam buttons
  document.querySelectorAll('.btn-save-exam').forEach(btn => {
    btn.addEventListener('click', async (e) => {
      e.preventDefault();
      const examId = btn.dataset.examId;
      try {
        const res = await fetch(`/api/exams/${examId}/save-toggle`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' }
        });
        const data = await res.json();
        if (data.success) {
          if (data.saved) {
            btn.innerHTML = '<i class="fas fa-bookmark text-primary"></i> Saved';
            btn.classList.add('saved');
          } else {
            btn.innerHTML = '<i class="far fa-bookmark"></i> Save';
            btn.classList.remove('saved');
          }
        } else if (res.status === 401) {
          window.location.href = '/login?next=' + encodeURIComponent(window.location.pathname);
        }
      } catch (err) {
        console.error('Error saving exam:', err);
      }
    });
  });

  // Global handler for select target exam buttons
  document.querySelectorAll('.btn-select-target').forEach(btn => {
    btn.addEventListener('click', async (e) => {
      e.preventDefault();
      const examId = btn.dataset.examId;
      try {
        const res = await fetch(`/api/exams/${examId}/select-toggle`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' }
        });
        const data = await res.json();
        if (data.success) {
          if (data.selected) {
            btn.innerHTML = '<i class="fas fa-check-circle text-success"></i> Preparing';
            btn.classList.add('selected');
          } else {
            btn.innerHTML = '<i class="fas fa-bullseye"></i> Set as Target';
            btn.classList.remove('selected');
          }
        } else if (res.status === 401) {
          window.location.href = '/login?next=' + encodeURIComponent(window.location.pathname);
        }
      } catch (err) {
        console.error('Error selecting target:', err);
      }
    });
  });
});
