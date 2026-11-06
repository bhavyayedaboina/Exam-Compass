// Exam Comparison & Syllabus Overlap Engine
document.addEventListener('DOMContentLoaded', () => {
  const compareBtn = document.getElementById('btnRunCompare');
  const comparisonResults = document.getElementById('comparisonResults');
  const examCheckboxes = document.querySelectorAll('.compare-exam-checkbox');

  if (compareBtn) {
    compareBtn.addEventListener('click', runComparison);
  }

  // Pre-select if URL has ids
  const urlParams = new URLSearchParams(window.location.search);
  const ids = urlParams.getAll('id');
  if (ids.length >= 2) {
    examCheckboxes.forEach(cb => {
      if (ids.includes(cb.value)) cb.checked = true;
    });
    runComparison();
  }

  async function runComparison() {
    const selected = [];
    document.querySelectorAll('.compare-exam-checkbox:checked').forEach(cb => {
      selected.push(parseInt(cb.value));
    });

    if (selected.length < 2) {
      alert('Please select at least 2 examinations (maximum 4) to compare.');
      return;
    }

    if (selected.length > 4) {
      alert('You can compare a maximum of 4 examinations simultaneously.');
      return;
    }

    if (comparisonResults) {
      comparisonResults.innerHTML = '<div style="text-align: center; padding: 40px;"><i class="fas fa-spinner fa-spin fa-2x"></i><p style="margin-top: 10px;">Analyzing syllabus databases and calculating topic overlaps...</p></div>';
    }

    try {
      const res = await fetch('/api/exams/compare', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ exam_ids: selected })
      });
      const data = await res.json();
      if (data.success) {
        renderComparison(data);
      } else {
        if (comparisonResults) {
          comparisonResults.innerHTML = `<div class="alert alert-danger">${data.message}</div>`;
        }
      }
    } catch (err) {
      console.error('Comparison error:', err);
      if (comparisonResults) {
        comparisonResults.innerHTML = '<div class="alert alert-danger">Error processing comparison. Please try again.</div>';
      }
    }
  }

  function renderComparison(data) {
    if (!comparisonResults) return;
    const exams = data.exams;
    const sa = data.syllabus_analysis;

    const escapeHtml = value =>
      String(value ?? '').replace(/[&<>"']/g, char => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
      })[char]);

    const sharedConceptDetails = Array.isArray(sa.common_topic_details)
      ? sa.common_topic_details
      : [];

    const sharedConceptSection = `
      <div style="margin-top: 24px;">
        <h3 style="color: #0B2545; margin-bottom: 6px;">
          <i class="fas fa-book-open" style="color: #2563EB;"></i>
          Shared Preparation Areas
        </h3>
        <p style="color: #64748B; font-size: 0.9rem; margin-bottom: 16px;">
          These concepts appear in the selected examinations. Prepare each
          shared area once and use that preparation across the relevant exams.
        </p>

        ${sharedConceptDetails.length
          ? `<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px;">
              ${sharedConceptDetails.map(detail => {
                const examSources = (detail.exam_sources || []).map(examSource => {
                  const sourceItems = (examSource.sources || []).map(source => `
                    <li style="margin-bottom: 4px;">
                      ${escapeHtml(source.subject)} — ${escapeHtml(source.topic)}
                    </li>
                  `).join('');

                  return `
                    <div style="margin-top: 10px;">
                      <strong style="color: #334155; font-size: 0.85rem;">
                        ${escapeHtml(examSource.exam_title)}
                      </strong>
                      <ul style="padding-left: 20px; margin: 5px 0; color: #475569; font-size: 0.83rem;">
                        ${sourceItems}
                      </ul>
                    </div>
                  `;
                }).join('');

                return `
                  <div style="background: #FFF; border: 1px solid #D1FAE5; border-left: 4px solid #10B981; border-radius: 8px; padding: 14px;">
                    <h4 style="color: #065F46; margin: 0; font-size: 1rem;">
                      ${escapeHtml(detail.concept)}
                    </h4>
                    ${examSources}
                    <p style="margin: 12px 0 0; padding-top: 9px; border-top: 1px solid #E2E8F0; color: #047857; font-size: 0.82rem; font-weight: 600;">
                      <i class="fas fa-check-circle"></i>
                      Prepare this area once for the relevant exams.
                    </p>
                  </div>
                `;
              }).join('')}
            </div>`
          : '<p style="color: #64748B;">No common preparation concepts were identified for these examinations.</p>'
        }
      </div>
    `;

    let html = `
      <!-- Syllabus Overlap Engine Highlight -->
      <div class="overlap-box">
        <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 16px;">
          <div>
            <h3 style="color: #0B2545; font-size: 1.3rem; margin-bottom: 4px;">
              <i class="fas fa-layer-group" style="color: #2563EB;"></i> Syllabus Overlap Analysis
            </h3>
            <p style="color: #64748B; font-size: 0.9rem; max-width: 600px;">${sa.calculation_notes}</p>
          </div>
          <div style="text-align: right;">
            <div style="font-size: 2.4rem; font-weight: 800; color: #10B981; line-height: 1;">${sa.overlap_percentage}%</div>
            <div style="font-size: 0.8rem; font-weight: 600; color: #475569; text-transform: uppercase;">Direct Topic Overlap</div>
          </div>
        </div>

        <div class="compat-progress" style="height: 12px; margin-top: 16px;">
          <div class="compat-bar" style="width: ${sa.overlap_percentage}%;"></div>
        </div>

        <div style="margin-top: 18px; display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
          <div style="background: #FFF; padding: 14px; border-radius: 8px; border: 1px solid #E2E8F0;">
            <h5 style="color: #065F46; font-size: 0.9rem; margin-bottom: 8px;">
              <i class="fas fa-check-double"></i> Common Subjects Across Exams (${sa.common_subjects.length})
            </h5>
            <div style="display: flex; flex-wrap: wrap; gap: 6px;">
              ${sa.common_subjects.length ? sa.common_subjects.map(s => `<span class="badge badge-success">${s}</span>`).join('') : '<span style="color: #64748B; font-size: 0.82rem;">No strictly identical subject names.</span>'}
            </div>
          </div>

          <div style="background: #FFF; padding: 14px; border-radius: 8px; border: 1px solid #E2E8F0;">
            <h5 style="color: #1E40AF; font-size: 0.9rem; margin-bottom: 8px;">
              <i class="fas fa-list-check"></i> Shared Topics Across Exams (${sa.common_topics.length})
            </h5>
            <div style="display: flex; flex-wrap: wrap; gap: 6px;">
              ${sa.common_topics.length ? sa.common_topics.map(t => `<span class="badge badge-info">${t}</span>`).join('') : '<span style="color: #64748B; font-size: 0.82rem;">Distinct subject-specific curricula.</span>'}
            </div>
          </div>
        </div>
      </div>

      ${sharedConceptSection}

      <!-- Structured Side-by-Side Comparison Table -->
      <div class="table-responsive" style="margin-top: 24px;">
        <table class="table">
          <thead>
            <tr>
              <th style="width: 220px;">Feature / Metric</th>
              ${exams.map(e => `
                <th style="min-width: 240px; font-size: 1.05rem;">
                  <a href="/exam/${e.slug || e.id}" style="color: #0B2545;">${e.title}</a>
                  <div style="font-size: 0.75rem; font-weight: normal; color: #64748B; margin-top: 4px;">${e.conducting_body}</div>
                </th>
              `).join('')}
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Category</strong></td>
              ${exams.map(e => `<td><span class="badge badge-secondary">${e.category_name}</span></td>`).join('')}
            </tr>
            <tr>
              <td><strong>Exam Level</strong></td>
              ${exams.map(e => `<td>${e.exam_level}</td>`).join('')}
            </tr>
            <tr>
              <td><strong>Difficulty Level</strong></td>
              ${exams.map(e => `<td><span class="badge badge-info">${e.difficulty_level}</span></td>`).join('')}
            </tr>
            <tr>
              <td><strong>Verification Status</strong></td>
              ${exams.map(e => `<td><span class="badge ${e.verification_status === 'Verified' ? 'badge-success' : 'badge-warning'}">${e.verification_status}</span></td>`).join('')}
            </tr>
            <tr>
              <td><strong>Min Qualification</strong></td>
              ${exams.map(e => `<td>${e.eligibility ? e.eligibility.min_qualification || 'Any Graduate' : 'Not recorded'}</td>`).join('')}
            </tr>
            <tr>
              <td><strong>Eligible Streams</strong></td>
              ${exams.map(e => `<td>${e.eligibility ? e.eligibility.eligible_streams || 'Any discipline' : 'Not recorded'}</td>`).join('')}
            </tr>
            <tr>
              <td><strong>Age Limit</strong></td>
              ${exams.map(e => {
                if (!e.eligibility) return '<td>N/A</td>';
                const min = e.eligibility.min_age ? `${e.eligibility.min_age} yrs` : 'No min';
                const max = e.eligibility.max_age ? `${e.eligibility.max_age} yrs` : 'No max';
                return `<td>${min} to ${max}</td>`;
              }).join('')}
            </tr>
            <tr>
              <td><strong>Selection Stages</strong></td>
              ${exams.map(e => `
                <td>
                  <ol style="padding-left: 16px; font-size: 0.85rem; margin: 0;">
                    ${e.stages.map(s => `<li>${s.stage_name} (${s.mode})</li>`).join('')}
                  </ol>
                </td>
              `).join('')}
            </tr>
            <tr>
              <td><strong>Exam-Specific Topics</strong></td>
              ${exams.map(e => {
                const spec = sa.exam_specific[e.id];
                if (!spec || !spec.specific_topics.length) return '<td><span style="color:#64748B;">None (All topics shared)</span></td>';
                return `
                  <td>
                    <div style="font-size: 0.82rem; font-weight: 600; color: #DC2626; margin-bottom: 4px;">${spec.specific_topics.length} Unique Topics:</div>
                    <ul style="padding-left: 16px; font-size: 0.82rem; color: #475569; margin: 0;">
                      ${spec.specific_topics.slice(0, 5).map(t => `<li>${t}</li>`).join('')}
                      ${spec.specific_topics.length > 5 ? `<li><em>+ ${spec.specific_topics.length - 5} more</em></li>` : ''}
                    </ul>
                  </td>
                `;
              }).join('')}
            </tr>
            <tr>
              <td><strong>Next Key Dates</strong></td>
              ${exams.map(e => {
                if (!e.dates.length) return '<td>Cycle dates to be announced</td>';
                return `
                  <td style="font-size: 0.84rem;">
                    ${e.dates.slice(0, 2).map(d => `<div><strong>${d.event_name}:</strong> ${d.event_date} (${d.date_type})</div>`).join('')}
                  </td>
                `;
              }).join('')}
            </tr>
          </tbody>
        </table>
      </div>

      <div style="text-align: center; margin-top: 24px;">
        <a href="/student/study-planner" class="btn btn-primary btn-lg">
          <i class="fas fa-calendar-alt"></i> Create Combined Study Plan for These Exams
        </a>
      </div>
    `;

    comparisonResults.innerHTML = html;
  }
});
