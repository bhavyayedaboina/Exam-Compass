// Study Planner Interactivity
document.addEventListener('DOMContentLoaded', () => {
  const planForm = document.getElementById('studyPlanForm');

  if (planForm) {
    planForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const examCheckboxes = document.querySelectorAll('.plan-exam-checkbox:checked');
      const examIds = Array.from(examCheckboxes).map(cb => parseInt(cb.value));

      if (examIds.length === 0) {
        alert('Please select at least one examination to create a study plan.');
        return;
      }

      const startDate = document.getElementById('planStartDate').value;
      const targetDate = document.getElementById('planTargetDate').value;
      const hoursPerDay = document.getElementById('planHoursPerDay').value;
      const daysPerWeek = document.getElementById('planDaysPerWeek').value;
      const prepLevel = document.getElementById('planPrepLevel').value;

      const submitBtn = planForm.querySelector('button[type="submit"]');
      const origText = submitBtn.innerHTML;
      submitBtn.disabled = true;
      submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating Schedule...';

      try {
        const res = await fetch('/api/study-plan/generate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            exam_ids: examIds,
            start_date: startDate,
            target_date: targetDate,
            hours_per_day: hoursPerDay,
            days_per_week: daysPerWeek,
            preparation_level: prepLevel
          })
        });

        const data = await res.json();
        if (data.success) {
          window.location.reload();
        } else {
          alert(data.message || 'Error generating plan.');
          submitBtn.disabled = false;
          submitBtn.innerHTML = origText;
        }
      } catch (err) {
        console.error('Error generating study plan:', err);
        alert('Server communication error. Please try again.');
        submitBtn.disabled = false;
        submitBtn.innerHTML = origText;
      }
    });
  }

  // Handle status update dropdown for study plan items
  document.querySelectorAll('.item-status-select').forEach(sel => {
    sel.addEventListener('change', async () => {
      const itemId = sel.dataset.itemId;
      const newStatus = sel.value;
      const originalValue = sel.dataset.prevStatus || 'pending';

      try {
        const res = await fetch(`/api/study-plan/items/${itemId}/status`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ status: newStatus })
        });
        const data = await res.json();
        if (data.success) {
          sel.dataset.prevStatus = newStatus;
          updateLocalProgressCounter();
        } else {
          sel.value = originalValue;
          alert('Could not update topic status.');
        }
      } catch (err) {
        sel.value = originalValue;
        console.error('Error updating status:', err);
      }
    });
  });

  function updateLocalProgressCounter() {
    const selects = document.querySelectorAll('.item-status-select');
    if (!selects.length) return;
    let completed = 0;
    selects.forEach(s => {
      if (s.value === 'completed') completed++;
    });
    const total = selects.length;
    const pct = Math.round((completed / total) * 100);

    const progressBar = document.getElementById('studyProgressBar');
    const progressText = document.getElementById('studyProgressText');
    if (progressBar) progressBar.style.width = pct + '%';
    if (progressText) progressText.textContent = `${pct}% Completed (${completed}/${total} topics)`;
  }
});
