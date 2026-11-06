// Exam Discovery Live Search & Filtering
document.addEventListener('DOMContentLoaded', () => {
  const searchInput = document.getElementById('discoverySearch');
  const categoryFilter = document.getElementById('categoryFilter');
  const qualificationFilter = document.getElementById('qualificationFilter');
  const streamFilter = document.getElementById('streamFilter');
  const levelFilter = document.getElementById('levelFilter');
  const resultsContainer = document.getElementById('discoveryResults');
  const resultsCount = document.getElementById('resultsCount');

  // Read the search keyword passed from the homepage
const urlParams = new URLSearchParams(window.location.search);
const initialQuery = urlParams.get('q') || '';

// Automatically populate the discovery search field
if (searchInput) {
  searchInput.value = initialQuery;
}


  let debounceTimer;

  async function fetchExams() {
    const q = searchInput ? searchInput.value.trim() : '';
    const cat = categoryFilter ? categoryFilter.value : '';
    const qual = qualificationFilter ? qualificationFilter.value : '';
    const stream = streamFilter ? streamFilter.value.trim() : '';
    const level = levelFilter ? levelFilter.value : '';

    const params = new URLSearchParams();
    if (q) params.append('q', q);
    if (cat) params.append('category', cat);
    if (qual) params.append('qualification', qual);
    if (stream) params.append('stream', stream);
    if (level) params.append('level', level);

    if (resultsContainer) {
      resultsContainer.innerHTML = '<div style="text-align: center; padding: 40px; color: #64748B;"><i class="fas fa-spinner fa-spin fa-2x"></i><p style="margin-top: 10px;">Finding matching competitive examinations...</p></div>';
    }

    try {
      const res = await fetch(`/api/exams/search?${params.toString()}`);
      const data = await res.json();
      if (data.success) {
        renderResults(data.exams);
        if (resultsCount) {
          resultsCount.textContent = `${data.count} examination${data.count === 1 ? '' : 's'} discovered`;
        }
      }
    } catch (err) {
      console.error('Error fetching exams:', err);
      if (resultsContainer) {
        resultsContainer.innerHTML = '<div class="alert alert-danger">Error retrieving examination records. Please try again.</div>';
      }
    }
  }

  function renderResults(exams) {
    if (!resultsContainer) return;
    if (exams.length === 0) {
      resultsContainer.innerHTML = `
        <div style="grid-column: 1 / -1; text-align: center; padding: 60px 20px; background: #FFF; border-radius: 12px; border: 1px dashed #CBD5E1;">
          <i class="fas fa-search fa-3x" style="color: #94A3B8; margin-bottom: 16px;"></i>
          <h3 style="color: #0B2545; margin-bottom: 8px;">No Examinations Found</h3>
          <p style="color: #64748B; max-width: 480px; margin: 0 auto;">Try clearing some filters or searching for common terms like GATE, SSC, UPSC, or Banking.</p>
        </div>
      `;
      return;
    }

    resultsContainer.innerHTML = exams.map(exam => {
      const statusBadge = exam.verification_status === 'Verified'
        ? '<span class="badge badge-success"><i class="fas fa-check-circle"></i> Verified</span>'
        : `<span class="badge badge-warning"><i class="fas fa-clock"></i> ${exam.verification_status}</span>`;

      const nextDate = exam.next_event_date
        ? `<div style="font-size: 0.82rem; color: #DC2626; font-weight: 600; margin-top: 8px;"><i class="far fa-calendar-alt"></i> ${exam.next_event_name || 'Event'}: ${exam.next_event_date}</div>`
        : `<div style="font-size: 0.82rem; color: #64748B; margin-top: 8px;"><i class="far fa-calendar"></i> Next cycle dates to be announced</div>`;

      return `
        <div class="card" style="display: flex; flex-direction: column; justify-content: space-between;">
          <div>
            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px;">
              <span class="badge badge-secondary">${exam.category_name}</span>
              ${statusBadge}
            </div>
            <h3 style="font-size: 1.15rem; color: #0B2545; font-weight: 700; margin-bottom: 6px;">
              <a href="/exam/${exam.slug || exam.id}">${exam.title}</a>
            </h3>
            <p style="font-size: 0.86rem; color: #475569; margin-bottom: 12px;">
              <i class="fas fa-university" style="color: #94A3B8; width: 16px;"></i> ${exam.conducting_body}
            </p>
            <div style="font-size: 0.84rem; background: #F8FAFC; padding: 10px; border-radius: 6px; margin-bottom: 12px; border: 1px solid #E2E8F0;">
              <div><strong>Min Qual:</strong> ${exam.min_qualification || 'Any Graduate'}</div>
              <div><strong>Level:</strong> ${exam.exam_level} | <strong>Difficulty:</strong> ${exam.difficulty_level}</div>
            </div>
            ${nextDate}
          </div>

          <div style="display: flex; gap: 8px; margin-top: 18px; border-top: 1px solid #F1F5F9; padding-top: 14px;">
            <a href="/exam/${exam.slug || exam.id}" class="btn btn-sm btn-primary" style="flex: 1;">
              View Details
            </a>
            <button class="btn btn-sm btn-outline-primary btn-check-eligibility" data-exam-id="${exam.id}" title="Check Eligibility">
              <i class="fas fa-user-check"></i>
            </button>
            <button class="btn btn-sm btn-secondary btn-save-exam" data-exam-id="${exam.id}" title="Save / Bookmark">
              <i class="far fa-bookmark"></i>
            </button>
          </div>
        </div>
      `;
    }).join('');

    // Attach eligibility modal triggers
    document.querySelectorAll('.btn-check-eligibility').forEach(btn => {
      btn.addEventListener('click', () => openEligibilityModal(btn.dataset.examId));
    });

    // Attach save / bookmark handlers
    document.querySelectorAll('.btn-save-exam').forEach(btn => {
      btn.addEventListener('click', async () => {
        const examId = btn.dataset.examId;
        btn.disabled = true;

        try {
          const response = await fetch(`/api/exams/${examId}/save-toggle`, {
            method: 'POST'
          });

          const data = await response.json();

          if (!response.ok || !data.success) {
            alert(data.message || 'Unable to update bookmark. Please try again.');
            return;
          }

          const icon = btn.querySelector('i');

          if (data.saved) {
            btn.classList.remove('btn-secondary', 'btn-outline-primary');
            btn.classList.add('btn-primary');
            icon.classList.remove('far');
            icon.classList.add('fas');
            btn.title = 'Remove Bookmark';
          } else {
            btn.classList.remove('btn-primary');
            btn.classList.add('btn-secondary');
            icon.classList.remove('fas');
            icon.classList.add('far');
            btn.title = 'Save / Bookmark';
          }

        } catch (error) {
          console.error('Bookmark error:', error);
          alert('Unable to update bookmark. Please check your connection.');
        } finally {
          btn.disabled = false;
        }
      });
    });
  }

  // Trigger search on input change with debounce
  function handleFilterChange() {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(fetchExams, 300);
  }

  if (searchInput) searchInput.addEventListener('input', handleFilterChange);
  if (categoryFilter) categoryFilter.addEventListener('change', handleFilterChange);
  if (qualificationFilter) qualificationFilter.addEventListener('change', handleFilterChange);
  if (streamFilter) streamFilter.addEventListener('input', handleFilterChange);
  if (levelFilter) levelFilter.addEventListener('change', handleFilterChange);

  // Initial fetch
  if (resultsContainer) {
    fetchExams();
  }
});

// Eligibility Modal Handler
async function openEligibilityModal(examId) {
  const modal = document.getElementById('eligibilityModal');
  const modalBody = document.getElementById('eligibilityModalBody');
  if (!modal || !modalBody) return;

  modal.classList.add('active');
  modalBody.innerHTML = '<div style="text-align: center; padding: 30px;"><i class="fas fa-spinner fa-spin fa-2x"></i><p style="margin-top: 10px;">Evaluating eligibility against verified criteria...</p></div>';

  try {
    const res = await fetch(`/api/exams/${examId}/eligibility`);
    const data = await res.json();

    if (!data.success) {
      modalBody.innerHTML = `
        <div class="alert alert-warning">
          <strong>Authentication Required:</strong> ${data.message}
          <div style="margin-top: 12px;">
            <a href="/login" class="btn btn-sm btn-primary">Log In</a>
            <a href="/register" class="btn btn-sm btn-outline-primary">Register Free</a>
          </div>
        </div>
      `;
      return;
    }

    const el = data.eligibility;
    let badgeClass = 'badge-warning';
    if (el.status === 'Eligible') badgeClass = 'badge-success';
    if (el.status === 'Not Eligible') badgeClass = 'badge-danger';

    modalBody.innerHTML = `
      <div style="margin-bottom: 16px;">
        <span class="badge ${badgeClass}" style="font-size: 0.95rem; padding: 6px 14px;">
          ${el.status}
        </span>
        <p style="font-weight: 600; color: #0B2545; margin-top: 10px;">${el.summary}</p>
      </div>

      ${el.is_provisional ? `
        <div class="alert alert-warning" style="font-size: 0.85rem;">
          <i class="fas fa-exclamation-triangle"></i>
          <strong>Provisional Evaluation:</strong> Official eligibility criteria or verification status is pending/unverified. The result is calculated based on current illustrative records.
        </div>
      ` : ''}

      ${el.criteria_satisfied.length ? `
        <div style="margin-bottom: 12px;">
          <h5 style="color: #065F46; font-size: 0.9rem; margin-bottom: 6px;"><i class="fas fa-check-circle"></i> Criteria Satisfied:</h5>
          <ul style="padding-left: 20px; font-size: 0.86rem; color: #334155;">
            ${el.criteria_satisfied.map(c => `<li>${c}</li>`).join('')}
          </ul>
        </div>
      ` : ''}

      ${el.criteria_failed.length ? `
        <div style="margin-bottom: 12px;">
          <h5 style="color: #991B1B; font-size: 0.9rem; margin-bottom: 6px;"><i class="fas fa-times-circle"></i> Criteria Not Satisfied:</h5>
          <ul style="padding-left: 20px; font-size: 0.86rem; color: #991B1B;">
            ${el.criteria_failed.map(c => `<li>${c}</li>`).join('')}
          </ul>
        </div>
      ` : ''}

      ${el.missing_info.length ? `
        <div style="margin-bottom: 12px;">
          <h5 style="color: #D97706; font-size: 0.9rem; margin-bottom: 6px;"><i class="fas fa-info-circle"></i> Missing Profile Information:</h5>
          <ul style="padding-left: 20px; font-size: 0.86rem; color: #475569;">
            ${el.missing_info.map(m => `<li>${m}</li>`).join('')}
          </ul>
          <div style="margin-top: 10px;">
            <a href="/student/profile" class="btn btn-sm btn-outline-primary">Complete Profile</a>
          </div>
        </div>
      ` : ''}
    `;
  } catch (err) {
    modalBody.innerHTML = '<div class="alert alert-danger">Failed to verify eligibility. Please try again.</div>';
  }
}

function closeEligibilityModal() {
  const modal = document.getElementById('eligibilityModal');
  if (modal) modal.classList.remove('active');
}
