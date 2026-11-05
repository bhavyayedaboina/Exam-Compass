// Interactive Mock Test Runner with Real-Time Countdown & Question Palette
document.addEventListener('DOMContentLoaded', () => {
  const runner = document.getElementById('testRunnerContainer');
  if (!runner) return;

  const testId = parseInt(runner.dataset.testId);
  const attemptId = parseInt(runner.dataset.attemptId);
  const durationMinutes = parseInt(runner.dataset.duration || 30);
  const questionsData = JSON.parse(runner.dataset.questionsJson || '[]');

  if (!questionsData.length) {
    alert('No questions found in this mock test.');
    return;
  }

  let currentIndex = 0;
  const answers = {}; // { question_id: option_id }
  let timeRemaining = durationMinutes * 60;
  let timerInterval = null;
  let startTime = Date.now();

  // Elements
  const timerDisplay = document.getElementById('timerDisplay');
  const qIndexDisplay = document.getElementById('currentQNumber');
  const qTextDisplay = document.getElementById('questionText');
  const qMarksDisplay = document.getElementById('questionMarks');
  const optionsContainer = document.getElementById('optionsContainer');
  const paletteContainer = document.getElementById('paletteGrid');
  const btnPrev = document.getElementById('btnPrevQ');
  const btnNext = document.getElementById('btnNextQ');
  const btnClear = document.getElementById('btnClearOption');
  const btnSubmit = document.getElementById('btnSubmitTest');
  const submitModal = document.getElementById('submitModal');
  const btnConfirmSubmit = document.getElementById('btnConfirmSubmit');

  // 1. Initialize Timer
  function startTimer() {
    updateTimerDisplay();
    timerInterval = setInterval(() => {
      timeRemaining--;
      updateTimerDisplay();

      if (timeRemaining <= 0) {
        clearInterval(timerInterval);
        alert('Time is up! Submitting your answers now.');
        submitTest();
      }
    }, 1000);
  }

  function updateTimerDisplay() {
    if (!timerDisplay) return;
    const m = Math.floor(timeRemaining / 60);
    const s = timeRemaining % 60;
    timerDisplay.textContent = `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
    if (timeRemaining <= 300) {
      timerDisplay.style.color = '#EF4444'; // Red warning for last 5 minutes
    }
  }

  // 2. Render Question Palette
  function renderPalette() {
    if (!paletteContainer) return;
    paletteContainer.innerHTML = questionsData.map((q, idx) => {
      const isAnswered = answers[q.id] !== undefined;
      const isActive = idx === currentIndex;
      let cls = 'palette-btn';
      if (isAnswered) cls += ' answered';
      else cls += ' unanswered';
      if (isActive) cls += ' active';

      return `<button type="button" class="${cls}" data-index="${idx}">${idx + 1}</button>`;
    }).join('');

    paletteContainer.querySelectorAll('.palette-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        currentIndex = parseInt(btn.dataset.index);
        renderCurrentQuestion();
      });
    });
  }

  // 3. Render Current Question
  function renderCurrentQuestion() {
    const q = questionsData[currentIndex];
    if (qIndexDisplay) qIndexDisplay.textContent = `Question ${currentIndex + 1} of ${questionsData.length}`;
    if (qMarksDisplay) qMarksDisplay.textContent = `+${q.marks} / -${q.negative_marks}`;
    if (qTextDisplay) qTextDisplay.textContent = q.question_text;

    // Render options
    if (optionsContainer) {
      optionsContainer.innerHTML = (q.options || []).map(opt => {
        const isSelected = answers[q.id] === opt.id;
        return `
          <div class="option-item ${isSelected ? 'selected' : ''}" data-opt-id="${opt.id}">
            <div class="option-letter">${opt.option_letter}</div>
            <div style="flex: 1; font-size: 0.95rem;">${opt.option_text}</div>
          </div>
        `;
      }).join('');

      optionsContainer.querySelectorAll('.option-item').forEach(item => {
        item.addEventListener('click', () => {
          const optId = parseInt(item.dataset.optId);
          answers[q.id] = optId;
          renderCurrentQuestion();
        });
      });
    }

    // Toggle navigation button visibility
    if (btnPrev) btnPrev.disabled = currentIndex === 0;
    if (btnNext) {
      btnNext.textContent = (currentIndex === questionsData.length - 1) ? 'Review' : 'Next';
    }

    renderPalette();
  }

  // Prev / Next actions
  if (btnPrev) {
    btnPrev.addEventListener('click', () => {
      if (currentIndex > 0) {
        currentIndex--;
        renderCurrentQuestion();
      }
    });
  }

  if (btnNext) {
    btnNext.addEventListener('click', () => {
      if (currentIndex < questionsData.length - 1) {
        currentIndex++;
        renderCurrentQuestion();
      } else {
        openSubmitModal();
      }
    });
  }

  if (btnClear) {
    btnClear.addEventListener('click', () => {
      const q = questionsData[currentIndex];
      delete answers[q.id];
      renderCurrentQuestion();
    });
  }

  if (btnSubmit) {
    btnSubmit.addEventListener('click', openSubmitModal);
  }

  function openSubmitModal() {
    if (!submitModal) return;
    const answeredCount = Object.keys(answers).length;
    const totalCount = questionsData.length;
    const unansweredCount = totalCount - answeredCount;

    const modalBody = document.getElementById('submitModalSummary');
    if (modalBody) {
      modalBody.innerHTML = `
        <div style="margin-bottom: 16px;">
          <p>Are you sure you want to finalize and submit this test?</p>
          <div style="background: #F8FAFC; padding: 14px; border-radius: 8px; border: 1px solid #E2E8F0; margin-top: 12px;">
            <div><strong>Answered Questions:</strong> <span style="color: #10B981; font-weight: 700;">${answeredCount}</span></div>
            <div><strong>Unattempted Questions:</strong> <span style="color: #EF4444; font-weight: 700;">${unansweredCount}</span></div>
            <div><strong>Time Remaining:</strong> <span>${timerDisplay.textContent}</span></div>
          </div>
        </div>
      `;
    }
    submitModal.classList.add('active');
  }

  if (btnConfirmSubmit) {
    btnConfirmSubmit.addEventListener('click', submitTest);
  }

  async function submitTest() {
    clearInterval(timerInterval);
    if (btnConfirmSubmit) {
      btnConfirmSubmit.disabled = true;
      btnConfirmSubmit.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Submitting & Evaluating...';
    }

    const elapsedSeconds = Math.floor((Date.now() - startTime) / 1000);

    try {
      const res = await fetch(`/api/tests/${attemptId}/submit`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          answers: answers,
          time_taken_seconds: elapsedSeconds
        })
      });

      const data = await res.json();
      if (data.success) {
        window.location.href = `/student/test-result/${attemptId}`;
      } else {
        alert(data.message || 'Error evaluating test.');
      }
    } catch (err) {
      console.error('Error submitting test:', err);
      alert('Error connecting to server. Please try again.');
    }
  }

  // Start execution
  startTimer();
  renderCurrentQuestion();
});

function closeSubmitModal() {
  const modal = document.getElementById('submitModal');
  if (modal) modal.classList.remove('active');
}
