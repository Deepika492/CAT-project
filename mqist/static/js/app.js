/**
 * app.js - Core Frontend Logic for MQIST
 * Manufacturing Quality Inspection and Machine Status Tracking System
 */

// ============================================================================
// Global Toast & Notification System
// ============================================================================

function showToast(type, title, message) {
  let container = document.getElementById('toastContainer');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toastContainer';
    container.className = 'toast-container';
    document.body.appendChild(container);
  }

  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;

  let iconClass = 'fa-solid fa-circle-check';
  if (type === 'error') iconClass = 'fa-solid fa-circle-exclamation';
  if (type === 'info') iconClass = 'fa-solid fa-circle-info';

  toast.innerHTML = `
    <i class="${iconClass} toast-icon"></i>
    <div class="toast-content">
      <div class="toast-title">${title}</div>
      <div class="toast-message">${message}</div>
    </div>
  `;

  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(60px)';
    setTimeout(() => {
      if (toast.parentNode) toast.parentNode.removeChild(toast);
    }, 300);
  }, 4000);
}

// ============================================================================
// Modal Utilities
// ============================================================================

function openModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) {
    modal.classList.add('open');
    document.body.style.overflow = 'hidden';
  }
}

function closeModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) {
    modal.classList.remove('open');
    document.body.style.overflow = 'auto';
  }
}

// Close modals when clicking overlay backdrop
document.addEventListener('click', (e) => {
  if (e.target.classList.contains('modal-overlay')) {
    e.target.classList.remove('open');
    document.body.style.overflow = 'auto';
  }
});

// ============================================================================
// Header Live Clock & Mobile Navigation
// ============================================================================

function initHeader() {
  function updateClock() {
    const clockEl = document.getElementById('liveClock');
    if (clockEl) {
      const now = new Date();
      const options = {
        weekday: 'short',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      };
      clockEl.textContent = now.toLocaleDateString('en-US', options);
    }
  }
  updateClock();
  setInterval(updateClock, 1000);

  const toggleBtn = document.getElementById('mobileMenuToggle');
  const sidebar = document.getElementById('sidebar');
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', () => {
      sidebar.classList.toggle('mobile-open');
    });
  }
}

// ============================================================================
// Formatters and Badge Generators
// ============================================================================

function renderStatusBadge(status) {
  let badgeClass = 'badge-in-progress';
  let icon = 'fa-gear fa-spin';

  switch (status) {
    case 'In Progress':
      badgeClass = 'badge-in-progress';
      icon = 'fa-gear';
      break;
    case 'Pending Inspection':
      badgeClass = 'badge-pending';
      icon = 'fa-clock';
      break;
    case 'Rework Required':
      badgeClass = 'badge-rework';
      icon = 'fa-triangle-exclamation';
      break;
    case 'Reinspection':
      badgeClass = 'badge-reinspection';
      icon = 'fa-rotate-right';
      break;
    case 'Completed':
      badgeClass = 'badge-completed';
      icon = 'fa-circle-check';
      break;
  }

  return `
    <span class="badge ${badgeClass}">
      <span class="badge-dot"></span>
      <i class="fa-solid ${icon}" style="font-size: 10px;"></i>
      ${status}
    </span>
  `;
}

function renderResultBadge(result) {
  if (result === 'Pass') {
    return `<span class="badge badge-pass"><span class="badge-dot"></span><i class="fa-solid fa-check"></i> Pass</span>`;
  } else {
    return `<span class="badge badge-fail"><span class="badge-dot"></span><i class="fa-solid fa-xmark"></i> Fail</span>`;
  }
}

function renderReworkStatusBadge(status) {
  let badgeClass = 'badge-open';
  if (status === 'In Progress') badgeClass = 'badge-in-progress';
  if (status === 'Awaiting Reinspection') badgeClass = 'badge-awaiting';
  if (status === 'Resolved') badgeClass = 'badge-resolved';

  return `<span class="badge ${badgeClass}"><span class="badge-dot"></span>${status}</span>`;
}

// ============================================================================
// Dashboard Logic
// ============================================================================

let statusChartInstance = null;
let machineTypeChartInstance = null;

async function loadDashboard() {
  try {
    const res = await fetch('/api/dashboard/stats');
    if (!res.ok) throw new Error('Failed to load dashboard metrics');
    const data = await res.json();

    // Summary Cards
    document.getElementById('dashTotalMachines').textContent = data.total_machines;
    document.getElementById('dashInProgress').textContent = data.in_progress;
    document.getElementById('dashPendingInspection').textContent = data.pending_inspection;
    document.getElementById('dashReworkRequired').textContent = data.rework_required;
    document.getElementById('dashCompleted').textContent = data.completed;

    // Render Charts
    renderStatusDistributionChart(data.status_distribution);
    renderMachineTypeChart(data.type_distribution);

    // Recent Inspections Table
    const recentTableBody = document.getElementById('dashRecentInspectionsBody');
    if (recentTableBody) {
      if (data.recent_inspections.length === 0) {
        recentTableBody.innerHTML = `<tr><td colspan="5" class="empty-state">No recent inspections recorded.</td></tr>`;
      } else {
        recentTableBody.innerHTML = data.recent_inspections.map(i => `
          <tr>
            <td><strong>${i.inspection_id}</strong></td>
            <td>
              <span class="machine-id-tag">${i.machine_id}</span>
              <div style="font-size: 11px; color: var(--text-muted);">${i.machine_name || ''}</div>
            </td>
            <td><span class="workstation-badge"><i class="fa-solid fa-industry"></i> ${i.workstation.split(':')[0]}</span></td>
            <td>${renderResultBadge(i.result)}</td>
            <td>
              <span style="font-size: 12px; color: var(--text-secondary);">${i.inspector_name}</span>
              <div style="font-size: 10px; color: var(--text-muted);">${i.inspection_date}</div>
            </td>
          </tr>
        `).join('');
      }
    }

    // Pending Inspection Machines Table
    const pendingTableBody = document.getElementById('dashPendingMachinesBody');
    if (pendingTableBody) {
      if (data.pending_machines.length === 0) {
        pendingTableBody.innerHTML = `<tr><td colspan="4" class="empty-state">No machines currently pending inspection.</td></tr>`;
      } else {
        pendingTableBody.innerHTML = data.pending_machines.map(m => `
          <tr>
            <td>
              <span class="machine-id-tag">${m.machine_id}</span>
              <div style="font-weight: 600; font-size: 12px; margin-top: 2px;">${m.name}</div>
            </td>
            <td><span class="machine-type-tag">${m.machine_type}</span></td>
            <td><span class="workstation-badge"><i class="fa-solid fa-wrench"></i> ${m.workstation.split(':')[0]}</span></td>
            <td>
              <button class="btn btn-primary btn-sm" onclick="quickRecordInspection('${m.machine_id}', '${m.workstation}')">
                <i class="fa-solid fa-clipboard-check"></i> Inspect
              </button>
            </td>
          </tr>
        `).join('');
      }
    }

  } catch (err) {
    console.error(err);
    showToast('error', 'Dashboard Error', 'Could not refresh dashboard statistics.');
  }
}

function renderStatusDistributionChart(distribution) {
  const ctx = document.getElementById('statusDistributionChart');
  if (!ctx) return;

  const labels = Object.keys(distribution);
  const counts = Object.values(distribution);

  const colors = [
    '#2563EB', // In Progress
    '#F59E0B', // Pending Inspection
    '#DC2626', // Rework Required
    '#7C3AED', // Reinspection
    '#10B981'  // Completed
  ];

  if (statusChartInstance) {
    statusChartInstance.destroy();
  }

  statusChartInstance = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: labels,
      datasets: [{
        data: counts,
        backgroundColor: colors,
        borderColor: '#FFFFFF',
        borderWidth: 2,
        hoverOffset: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: {
            boxWidth: 12,
            font: { family: 'Inter', size: 11, weight: '500' },
            padding: 14
          }
        }
      },
      cutout: '68%'
    }
  });
}

function renderMachineTypeChart(typeDistribution) {
  const ctx = document.getElementById('machineTypeChart');
  if (!ctx) return;

  const labels = Object.keys(typeDistribution);
  const counts = Object.values(typeDistribution);

  if (machineTypeChartInstance) {
    machineTypeChartInstance.destroy();
  }

  machineTypeChartInstance = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Machines Active',
        data: counts,
        backgroundColor: '#FFCD00',
        borderColor: '#111317',
        borderWidth: 1,
        borderRadius: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          beginAtZero: true,
          ticks: { stepSize: 1, font: { family: 'Inter', size: 11 } },
          grid: { color: '#E2E8F0' }
        },
        x: {
          ticks: { font: { family: 'Inter', size: 11 } },
          grid: { display: false }
        }
      },
      plugins: {
        legend: { display: false }
      }
    }
  });
}

// ============================================================================
// Machine Management Logic
// ============================================================================

let currentMachinesList = [];
let machineToDeleteId = null;

async function loadMachines() {
  const search = document.getElementById('machineSearchInput')?.value || '';
  const status = document.getElementById('machineStatusFilter')?.value || 'All';
  const type = document.getElementById('machineTypeFilter')?.value || 'All';

  try {
    const url = `/api/machines?search=${encodeURIComponent(search)}&status=${encodeURIComponent(status)}&type=${encodeURIComponent(type)}`;
    const res = await fetch(url);
    if (!res.ok) throw new Error('Failed to load machines');
    const machines = await res.json();
    currentMachinesList = machines;

    const tbody = document.getElementById('machinesTableBody');
    if (!tbody) return;

    if (machines.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="7" class="empty-state">
            <i class="fa-solid fa-tractor"></i>
            <div>No machines found matching the selected filters.</div>
          </td>
        </tr>
      `;
      return;
    }

    tbody.innerHTML = machines.map(m => `
      <tr>
        <td>
          <span class="machine-id-tag">${m.machine_id}</span>
        </td>
        <td>
          <div style="font-weight: 600; color: var(--text-main);">${m.name}</div>
          <div style="font-size: 11px; color: var(--text-muted);">${m.notes || 'No remarks recorded'}</div>
        </td>
        <td><span class="machine-type-tag">${m.machine_type}</span></td>
        <td><span class="workstation-badge"><i class="fa-solid fa-wrench"></i> ${m.workstation}</span></td>
        <td>${renderStatusBadge(m.status)}</td>
        <td style="font-size: 12px; color: var(--text-muted);">${m.registration_date}</td>
        <td>
          <div style="display: flex; gap: 6px;">
            <button class="btn btn-secondary btn-sm" title="View Machine Details" onclick="viewMachineDetails('${m.machine_id}')">
              <i class="fa-solid fa-eye"></i>
            </button>
            <button class="btn btn-secondary btn-sm" title="Edit Machine" onclick="openEditMachineModal('${m.machine_id}')">
              <i class="fa-solid fa-pen"></i>
            </button>
            <button class="btn btn-danger btn-sm" title="Delete Machine" onclick="promptDeleteMachine('${m.machine_id}', '${m.name}')">
              <i class="fa-solid fa-trash"></i>
            </button>
          </div>
        </td>
      </tr>
    `).join('');

  } catch (err) {
    console.error(err);
    showToast('error', 'Error', 'Failed to fetch machine records.');
  }
}

async function openAddMachineModal() {
  try {
    const res = await fetch('/api/machines/next-id');
    const data = await res.json();
    document.getElementById('addMachineId').value = data.next_id;
  } catch (err) {
    document.getElementById('addMachineId').value = 'MQ-1001';
  }

  document.getElementById('addMachineForm').reset();
  // Set default registration date to today
  document.getElementById('addMachineDate').value = new Date().toISOString().split('T')[0];
  openModal('addMachineModal');
}

async function submitAddMachine(e) {
  e.preventDefault();

  const payload = {
    machine_id: document.getElementById('addMachineId').value.trim(),
    name: document.getElementById('addMachineName').value.trim(),
    machine_type: document.getElementById('addMachineType').value,
    workstation: document.getElementById('addMachineWorkstation').value,
    status: document.getElementById('addMachineStatus').value,
    registration_date: document.getElementById('addMachineDate').value,
    notes: document.getElementById('addMachineNotes').value.trim()
  };

  if (!payload.name || !payload.machine_type || !payload.workstation) {
    showToast('error', 'Validation Error', 'Please complete all required fields.');
    return;
  }

  try {
    const res = await fetch('/api/machines', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const result = await res.json();

    if (!res.ok) {
      showToast('error', 'Registration Failed', result.error || 'Server error.');
      return;
    }

    showToast('success', 'Machine Registered', result.message);
    closeModal('addMachineModal');
    loadMachines();
  } catch (err) {
    console.error(err);
    showToast('error', 'Network Error', 'Failed to save new machine.');
  }
}

async function openEditMachineModal(machineId) {
  try {
    const res = await fetch(`/api/machines/${machineId}`);
    if (!res.ok) throw new Error('Machine not found');
    const m = await res.json();

    document.getElementById('editMachineId').value = m.machine_id;
    document.getElementById('editMachineName').value = m.name;
    document.getElementById('editMachineType').value = m.machine_type;
    document.getElementById('editMachineWorkstation').value = m.workstation;
    document.getElementById('editMachineStatus').value = m.status;
    document.getElementById('editMachineNotes').value = m.notes || '';

    openModal('editMachineModal');
  } catch (err) {
    showToast('error', 'Error', 'Failed to load machine details for editing.');
  }
}

async function submitEditMachine(e) {
  e.preventDefault();

  const machineId = document.getElementById('editMachineId').value;
  const payload = {
    name: document.getElementById('editMachineName').value.trim(),
    machine_type: document.getElementById('editMachineType').value,
    workstation: document.getElementById('editMachineWorkstation').value,
    status: document.getElementById('editMachineStatus').value,
    notes: document.getElementById('editMachineNotes').value.trim(),
    remarks: 'Updated machine parameters in Machine Management'
  };

  try {
    const res = await fetch(`/api/machines/${machineId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const result = await res.json();

    if (!res.ok) {
      showToast('error', 'Update Failed', result.error || 'Server error');
      return;
    }

    showToast('success', 'Update Successful', result.message);
    closeModal('editMachineModal');
    loadMachines();
  } catch (err) {
    showToast('error', 'Error', 'Failed to update machine.');
  }
}

function promptDeleteMachine(machineId, machineName) {
  machineToDeleteId = machineId;
  document.getElementById('deleteMachineTargetName').textContent = `${machineId} - ${machineName}`;
  openModal('deleteMachineConfirmModal');
}

async function executeDeleteMachine() {
  if (!machineToDeleteId) return;

  try {
    const res = await fetch(`/api/machines/${machineToDeleteId}`, {
      method: 'DELETE'
    });
    const result = await res.json();

    if (!res.ok) {
      showToast('error', 'Delete Failed', result.error || 'Server error');
      return;
    }

    showToast('success', 'Deleted', result.message);
    closeModal('deleteMachineConfirmModal');
    machineToDeleteId = null;
    loadMachines();
  } catch (err) {
    showToast('error', 'Error', 'Failed to delete machine.');
  }
}

// ============================================================================
// Machine Details & Visual Workflow
// ============================================================================

async function viewMachineDetails(machineId) {
  try {
    const res = await fetch(`/api/machines/${machineId}`);
    if (!res.ok) throw new Error('Machine not found');
    const m = await res.json();

    document.getElementById('detailMachineId').textContent = m.machine_id;
    document.getElementById('detailMachineName').textContent = m.name;
    document.getElementById('detailMachineType').textContent = m.machine_type;
    document.getElementById('detailWorkstation').textContent = m.workstation;
    document.getElementById('detailStatusBadge').innerHTML = renderStatusBadge(m.status);
    document.getElementById('detailRegDate').textContent = m.registration_date;
    document.getElementById('detailLastUpdated').textContent = m.updated_at;
    document.getElementById('detailNotes').textContent = m.notes || 'None';

    // Update Visual Workflow Component
    updateVisualWorkflowStepper(m.status);

    // Render inspections for this machine
    const inspContainer = document.getElementById('detailInspectionsList');
    if (inspContainer) {
      if (!m.inspections || m.inspections.length === 0) {
        inspContainer.innerHTML = `<div class="empty-state" style="padding: 16px;"><i class="fa-solid fa-clipboard" style="font-size: 24px;"></i><div>No inspections recorded yet.</div></div>`;
      } else {
        inspContainer.innerHTML = m.inspections.map(i => `
          <div style="border: 1px solid var(--border-light); border-radius: 6px; padding: 10px 12px; margin-bottom: 8px; background: #FFF;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
              <strong>${i.inspection_id} (${i.inspection_date})</strong>
              ${renderResultBadge(i.result)}
            </div>
            <div style="font-size: 11px; color: var(--text-muted);">${i.workstation} | Inspector: ${i.inspector_name}</div>
            ${i.defect_description ? `<div style="font-size: 12px; color: #DC2626; margin-top: 4px;"><strong>Defect:</strong> ${i.defect_description}</div>` : ''}
            ${i.corrective_action ? `<div style="font-size: 12px; color: var(--text-secondary); margin-top: 2px;"><strong>Action:</strong> ${i.corrective_action}</div>` : ''}
          </div>
        `).join('');
      }
    }

    // Render defects for this machine
    const defectsContainer = document.getElementById('detailDefectsList');
    if (defectsContainer) {
      if (!m.defects || m.defects.length === 0) {
        defectsContainer.innerHTML = `<div class="empty-state" style="padding: 16px;"><i class="fa-solid fa-check-double" style="font-size: 24px;"></i><div>Zero defects recorded.</div></div>`;
      } else {
        defectsContainer.innerHTML = m.defects.map(d => `
          <div style="border: 1px solid var(--border-light); border-radius: 6px; padding: 10px 12px; margin-bottom: 8px; background: #FFF;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
              <strong>${d.defect_id} (${d.date_reported})</strong>
              ${renderReworkStatusBadge(d.rework_status)}
            </div>
            <div style="font-size: 12px; color: var(--text-main); margin-bottom: 4px;">${d.defect_description}</div>
            <div style="font-size: 11px; color: var(--text-secondary);"><strong>Corrective Action:</strong> ${d.corrective_action || 'Pending'}</div>
          </div>
        `).join('');
      }
    }

    // Render Status History Timeline
    const historyContainer = document.getElementById('detailHistoryTimeline');
    if (historyContainer) {
      if (!m.status_history || m.status_history.length === 0) {
        historyContainer.innerHTML = `<div class="empty-state" style="padding: 16px;">No status change log.</div>`;
      } else {
        historyContainer.innerHTML = m.status_history.map(h => `
          <div class="timeline-item">
            <div class="timeline-dot"></div>
            <div class="timeline-content">
              <div class="timeline-header">
                <strong>Status changed to: ${h.new_status}</strong>
                <span class="timeline-time">${h.timestamp}</span>
              </div>
              <div class="timeline-desc">${h.remarks || 'Standard stage transition'} (${h.changed_by})</div>
            </div>
          </div>
        `).join('');
      }
    }

    openModal('machineDetailModal');
  } catch (err) {
    showToast('error', 'Error', 'Failed to retrieve complete machine record.');
  }
}

function updateVisualWorkflowStepper(status) {
  // Workflow: 1. Assembly -> 2. Quality Inspection -> 3. Rework -> 4. Reinspection -> 5. Completed
  const step1 = document.getElementById('wfStep1'); // Assembly / In Progress
  const step2 = document.getElementById('wfStep2'); // Quality Inspection
  const step3 = document.getElementById('wfStep3'); // Rework
  const step4 = document.getElementById('wfStep4'); // Reinspection
  const step5 = document.getElementById('wfStep5'); // Completed

  const steps = [step1, step2, step3, step4, step5];
  steps.forEach(s => {
    if (s) {
      s.className = 'workflow-step';
    }
  });

  if (status === 'In Progress') {
    if (step1) step1.classList.add('active');
  } else if (status === 'Pending Inspection') {
    if (step1) step1.classList.add('done');
    if (step2) step2.classList.add('active');
  } else if (status === 'Rework Required') {
    if (step1) step1.classList.add('done');
    if (step2) step2.classList.add('done');
    if (step3) step3.classList.add('rework-active');
  } else if (status === 'Reinspection') {
    if (step1) step1.classList.add('done');
    if (step2) step2.classList.add('done');
    if (step3) step3.classList.add('done');
    if (step4) step4.classList.add('active');
  } else if (status === 'Completed') {
    steps.forEach(s => { if (s) s.classList.add('done'); });
  }
}

// ============================================================================
// Machine Status Tracking Page Logic
// ============================================================================

async function loadTrackingData() {
  try {
    const res = await fetch('/api/machines');
    if (!res.ok) throw new Error('Failed to load tracking data');
    const machines = await res.json();

    const container = document.getElementById('trackingMachinesGrid');
    if (!container) return;

    if (machines.length === 0) {
      container.innerHTML = `
        <div class="empty-state" style="grid-column: 1 / -1;">
          <i class="fa-solid fa-list-check"></i>
          <div>No machine tracked yet. Click "+ Add Machine" to begin.</div>
        </div>
      `;
      return;
    }

    container.innerHTML = machines.map(m => `
      <div class="card" style="margin-bottom: 0;">
        <div class="card-header">
          <div>
            <span class="machine-id-tag">${m.machine_id}</span>
            <span class="machine-type-tag" style="margin-left: 6px;">${m.machine_type}</span>
          </div>
          <div>${renderStatusBadge(m.status)}</div>
        </div>
        <div class="card-body">
          <h4 style="font-size: 16px; margin-bottom: 8px;">${m.name}</h4>
          <div style="font-size: 12px; color: var(--text-muted); margin-bottom: 12px;">
            <i class="fa-solid fa-location-dot" style="color: var(--cat-yellow-dark);"></i> ${m.workstation}
          </div>

          <!-- Mini Workflow Stepper -->
          <div style="display: flex; align-items: center; justify-content: space-between; font-size: 11px; margin: 16px 0; background: #F8FAFC; padding: 10px; border-radius: 6px; border: 1px solid var(--border-light);">
            <div style="text-align: center; color: ${m.status === 'In Progress' ? '#2563EB; font-weight:700;' : '#10B981;'}">
              <i class="fa-solid fa-wrench"></i><br>Build
            </div>
            <i class="fa-solid fa-arrow-right" style="color: #CBD5E1; font-size: 10px;"></i>
            <div style="text-align: center; color: ${m.status === 'Pending Inspection' ? '#F59E0B; font-weight:700;' : (m.status === 'Completed' ? '#10B981;' : '#64748B;')}">
              <i class="fa-solid fa-magnifying-glass"></i><br>Inspect
            </div>
            <i class="fa-solid fa-arrow-right" style="color: #CBD5E1; font-size: 10px;"></i>
            <div style="text-align: center; color: ${m.status === 'Rework Required' ? '#DC2626; font-weight:700;' : (m.status === 'Reinspection' ? '#7C3AED; font-weight:700;' : '#64748B;')}">
              <i class="fa-solid fa-screwdriver-wrench"></i><br>Rework
            </div>
            <i class="fa-solid fa-arrow-right" style="color: #CBD5E1; font-size: 10px;"></i>
            <div style="text-align: center; color: ${m.status === 'Completed' ? '#10B981; font-weight:700;' : '#64748B;'}">
              <i class="fa-solid fa-circle-check"></i><br>Done
            </div>
          </div>

          <div style="display: flex; justify-content: space-between; align-items: center; font-size: 11px; color: var(--text-muted); margin-bottom: 14px;">
            <span><i class="fa-regular fa-clock"></i> Updated: ${m.updated_at.split(' ')[0]}</span>
          </div>

          <div style="display: flex; gap: 8px;">
            <button class="btn btn-primary btn-sm" style="flex: 1;" onclick="openUpdateStatusModal('${m.machine_id}', '${m.name}', '${m.status}', '${m.workstation}')">
              <i class="fa-solid fa-arrows-rotate"></i> Update Status
            </button>
            <button class="btn btn-secondary btn-sm" onclick="viewMachineDetails('${m.machine_id}')">
              <i class="fa-solid fa-circle-info"></i> Details
            </button>
          </div>
        </div>
      </div>
    `).join('');

  } catch (err) {
    showToast('error', 'Tracking Error', 'Failed to retrieve live tracking data.');
  }
}

function openUpdateStatusModal(machineId, name, status, workstation) {
  document.getElementById('updateStatusMachineId').value = machineId;
  document.getElementById('updateStatusTitle').textContent = `${machineId} - ${name}`;
  document.getElementById('updateStatusSelect').value = status;
  document.getElementById('updateStatusWorkstation').value = workstation;
  document.getElementById('updateStatusRemarks').value = '';
  openModal('updateStatusModal');
}

async function submitUpdateStatus(e) {
  e.preventDefault();

  const machineId = document.getElementById('updateStatusMachineId').value;
  const payload = {
    status: document.getElementById('updateStatusSelect').value,
    workstation: document.getElementById('updateStatusWorkstation').value,
    changed_by: document.getElementById('updateStatusUser').value.trim() || 'Floor Supervisor',
    remarks: document.getElementById('updateStatusRemarks').value.trim() || 'Manual status change'
  };

  try {
    const res = await fetch(`/api/machines/${machineId}/status`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const result = await res.json();

    if (!res.ok) {
      showToast('error', 'Update Failed', result.error || 'Server error');
      return;
    }

    showToast('success', 'Status Updated', result.message);
    closeModal('updateStatusModal');
    loadTrackingData();
  } catch (err) {
    showToast('error', 'Error', 'Failed to update machine tracking status.');
  }
}

// ============================================================================
// Quality Inspection Management Logic
// ============================================================================

async function loadInspections() {
  const search = document.getElementById('inspSearchInput')?.value || '';
  const result = document.getElementById('inspResultFilter')?.value || 'All';
  const fromDate = document.getElementById('inspFromDate')?.value || '';
  const toDate = document.getElementById('inspToDate')?.value || '';

  try {
    const url = `/api/inspections?search=${encodeURIComponent(search)}&result=${encodeURIComponent(result)}&from_date=${encodeURIComponent(fromDate)}&to_date=${encodeURIComponent(toDate)}`;
    const res = await fetch(url);
    if (!res.ok) throw new Error('Failed to fetch inspections');
    const inspections = await res.json();

    const tbody = document.getElementById('inspectionsTableBody');
    if (!tbody) return;

    if (inspections.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="7" class="empty-state">
            <i class="fa-solid fa-clipboard-question"></i>
            <div>No inspection records found.</div>
          </td>
        </tr>
      `;
      return;
    }

    tbody.innerHTML = inspections.map(i => `
      <tr>
        <td><strong>${i.inspection_id}</strong></td>
        <td>
          <span class="machine-id-tag">${i.machine_id}</span>
          <div style="font-size: 11px; color: var(--text-muted);">${i.machine_name || ''}</div>
        </td>
        <td><span class="workstation-badge"><i class="fa-solid fa-wrench"></i> ${i.workstation}</span></td>
        <td style="font-size: 12px;">${i.inspection_date}</td>
        <td>${renderResultBadge(i.result)}</td>
        <td style="font-size: 12px; color: var(--text-secondary);">${i.inspector_name}</td>
        <td>
          <button class="btn btn-secondary btn-sm" onclick="viewInspectionDetails('${i.inspection_id}')">
            <i class="fa-solid fa-eye"></i> Details
          </button>
        </td>
      </tr>
    `).join('');

  } catch (err) {
    showToast('error', 'Error', 'Failed to retrieve inspections list.');
  }
}

async function populateMachineSelectOptions() {
  try {
    const res = await fetch('/api/machines');
    const machines = await res.json();

    const select = document.getElementById('inspMachineSelect');
    if (!select) return;

    select.innerHTML = `<option value="">-- Choose Machine for Inspection --</option>` + machines.map(m => `
      <option value="${m.machine_id}" data-workstation="${m.workstation}" data-status="${m.status}">
        ${m.machine_id} - ${m.name} (${m.status})
      </option>
    `).join('');

    select.addEventListener('change', (e) => {
      const selected = select.options[select.selectedIndex];
      if (selected && selected.dataset.workstation) {
        document.getElementById('inspWorkstation').value = selected.dataset.workstation;
      }
    });

  } catch (err) {
    console.error('Failed to populate machines select', err);
  }
}

function quickRecordInspection(machineId, workstation) {
  openRecordInspectionModal();
  setTimeout(() => {
    const select = document.getElementById('inspMachineSelect');
    if (select) {
      select.value = machineId;
      document.getElementById('inspWorkstation').value = workstation;
    }
  }, 200);
}

function openRecordInspectionModal() {
  populateMachineSelectOptions();
  document.getElementById('recordInspectionForm').reset();
  document.getElementById('inspDate').value = new Date().toISOString().split('T')[0];
  
  // Default to Pass
  setInspectionResultUI('Pass');
  openModal('recordInspectionModal');
}

function setInspectionResultUI(result) {
  const defectBox = document.getElementById('inspDefectDetailsSection');
  const postPassBox = document.getElementById('inspPostPassSection');
  const passRadio = document.getElementById('inspRadioPass');
  const failRadio = document.getElementById('inspRadioFail');
  const passCard = document.getElementById('radioCardPass');
  const failCard = document.getElementById('radioCardFail');

  if (result === 'Pass') {
    passRadio.checked = true;
    failRadio.checked = false;
    passCard.classList.add('pass-selected');
    failCard.classList.remove('fail-selected');
    if (defectBox) defectBox.style.display = 'none';
    if (postPassBox) postPassBox.style.display = 'block';
  } else {
    passRadio.checked = false;
    failRadio.checked = true;
    passCard.classList.remove('pass-selected');
    failCard.classList.add('fail-selected');
    if (defectBox) defectBox.style.display = 'block';
    if (postPassBox) postPassBox.style.display = 'none';
  }
}

async function submitRecordInspection(e) {
  e.preventDefault();

  const result = document.querySelector('input[name="inspection_result"]:checked')?.value || 'Pass';
  const defectDesc = document.getElementById('inspDefectDesc').value.trim();

  if (result === 'Fail' && !defectDesc) {
    showToast('error', 'Mandatory Field', 'Please provide a defect description for failed inspections.');
    return;
  }

  const payload = {
    machine_id: document.getElementById('inspMachineSelect').value,
    workstation: document.getElementById('inspWorkstation').value,
    inspection_date: document.getElementById('inspDate').value,
    result: result,
    inspector_name: document.getElementById('inspInspectorName').value.trim(),
    defect_description: defectDesc,
    corrective_action: document.getElementById('inspCorrectiveAction').value.trim(),
    remarks: document.getElementById('inspRemarks').value.trim(),
    post_pass_status: document.getElementById('inspPostPassStatus')?.value || 'Completed'
  };

  if (!payload.machine_id || !payload.workstation || !payload.inspector_name) {
    showToast('error', 'Validation Error', 'Please complete all required fields.');
    return;
  }

  try {
    const res = await fetch('/api/inspections', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();

    if (!res.ok) {
      showToast('error', 'Inspection Error', data.error || 'Server error.');
      return;
    }

    if (result === 'Fail') {
      showToast('error', 'Inspection Recorded (FAIL)', `${data.message} Machine status set to 'Rework Required'. Defect ID: ${data.defect_id}`);
    } else {
      showToast('success', 'Inspection Recorded (PASS)', `${data.message} Machine status updated to '${data.new_machine_status}'.`);
    }

    closeModal('recordInspectionModal');
    loadInspections();
  } catch (err) {
    showToast('error', 'Error', 'Failed to save inspection.');
  }
}

async function viewInspectionDetails(inspectionId) {
  try {
    const res = await fetch(`/api/inspections/${inspectionId}`);
    if (!res.ok) throw new Error('Inspection not found');
    const insp = await res.json();

    document.getElementById('viewInspId').textContent = insp.inspection_id;
    document.getElementById('viewInspMachine').textContent = `${insp.machine_id} - ${insp.machine_name || ''}`;
    document.getElementById('viewInspWorkstation').textContent = insp.workstation;
    document.getElementById('viewInspDate').textContent = insp.inspection_date;
    document.getElementById('viewInspResult').innerHTML = renderResultBadge(insp.result);
    document.getElementById('viewInspInspector').textContent = insp.inspector_name;
    document.getElementById('viewInspRemarks').textContent = insp.remarks || 'No additional remarks.';

    const defectCard = document.getElementById('viewInspDefectSection');
    if (insp.result === 'Fail') {
      defectCard.style.display = 'block';
      document.getElementById('viewInspDefectDesc').textContent = insp.defect_description || 'None';
      document.getElementById('viewInspCorrectiveAction').textContent = insp.corrective_action || 'Not yet defined';
    } else {
      defectCard.style.display = 'none';
    }

    openModal('inspectionDetailModal');
  } catch (err) {
    showToast('error', 'Error', 'Failed to load inspection details.');
  }
}

// ============================================================================
// Defect & Rework Management Logic
// ============================================================================

async function loadDefects() {
  const search = document.getElementById('defectSearchInput')?.value || '';
  const reworkStatus = document.getElementById('defectStatusFilter')?.value || 'All';

  try {
    const url = `/api/defects?search=${encodeURIComponent(search)}&rework_status=${encodeURIComponent(reworkStatus)}`;
    const res = await fetch(url);
    if (!res.ok) throw new Error('Failed to load defects');
    const defects = await res.json();

    const tbody = document.getElementById('defectsTableBody');
    if (!tbody) return;

    if (defects.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="7" class="empty-state">
            <i class="fa-solid fa-shield-check"></i>
            <div>No active defects found. All quality gates clear!</div>
          </td>
        </tr>
      `;
      return;
    }

    tbody.innerHTML = defects.map(d => `
      <tr>
        <td><strong>${d.defect_id}</strong></td>
        <td>
          <span class="machine-id-tag">${d.machine_id}</span>
          <div style="font-size: 11px; color: var(--text-muted);">${d.machine_name || ''}</div>
        </td>
        <td style="max-width: 250px;">
          <div style="font-weight: 600; color: #DC2626; font-size: 12px;">${d.defect_description}</div>
          <div style="font-size: 11px; color: var(--text-secondary); margin-top: 2px;">
            <strong>Action:</strong> ${d.corrective_action || 'Pending specification'}
          </div>
        </td>
        <td style="font-size: 12px;">${d.date_reported}</td>
        <td>${renderReworkStatusBadge(d.rework_status)}</td>
        <td>
          ${d.reinspection_result === 'Pass' ? '<span class="badge badge-pass">Reinspect: Pass</span>' :
            (d.reinspection_result === 'Fail' ? '<span class="badge badge-fail">Reinspect: Fail</span>' :
            '<span class="badge" style="background:#F1F5F9; color:#64748B;">Pending</span>')}
        </td>
        <td>
          <div style="display: flex; gap: 6px;">
            <button class="btn btn-secondary btn-sm" title="Update Rework Status" onclick="openUpdateReworkModal('${d.defect_id}')">
              <i class="fa-solid fa-wrench"></i> Rework
            </button>
            <button class="btn btn-primary btn-sm" title="Record Reinspection" onclick="openReinspectModal('${d.defect_id}', '${d.machine_id}')">
              <i class="fa-solid fa-rotate-right"></i> Reinspect
            </button>
          </div>
        </td>
      </tr>
    `).join('');

  } catch (err) {
    showToast('error', 'Error', 'Failed to retrieve defects list.');
  }
}

async function openUpdateReworkModal(defectId) {
  try {
    const res = await fetch(`/api/defects/${defectId}`);
    if (!res.ok) throw new Error('Defect not found');
    const d = await res.json();

    document.getElementById('reworkDefectId').value = d.defect_id;
    document.getElementById('reworkTitle').textContent = `${d.defect_id} (${d.machine_id})`;
    document.getElementById('reworkDefectDesc').textContent = d.defect_description;
    document.getElementById('reworkCorrectiveAction').value = d.corrective_action || '';
    document.getElementById('reworkStatusSelect').value = d.rework_status;

    openModal('updateReworkModal');
  } catch (err) {
    showToast('error', 'Error', 'Failed to open defect rework modal.');
  }
}

async function submitUpdateRework(e) {
  e.preventDefault();

  const defectId = document.getElementById('reworkDefectId').value;
  const payload = {
    corrective_action: document.getElementById('reworkCorrectiveAction').value.trim(),
    rework_status: document.getElementById('reworkStatusSelect').value
  };

  try {
    const res = await fetch(`/api/defects/${defectId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const result = await res.json();

    if (!res.ok) {
      showToast('error', 'Update Failed', result.error || 'Server error.');
      return;
    }

    showToast('success', 'Rework Updated', result.message);
    closeModal('updateReworkModal');
    loadDefects();
  } catch (err) {
    showToast('error', 'Error', 'Failed to update rework status.');
  }
}

function openReinspectModal(defectId, machineId) {
  document.getElementById('reinspectDefectId').value = defectId;
  document.getElementById('reinspectTitle').textContent = `Reinspection for Defect ${defectId} (Machine: ${machineId})`;
  document.getElementById('reinspectResultPass').checked = true;
  document.getElementById('reinspectInspector').value = '';
  document.getElementById('reinspectRemarks').value = '';
  openModal('recordReinspectionModal');
}

async function submitReinspection(e) {
  e.preventDefault();

  const defectId = document.getElementById('reinspectDefectId').value;
  const result = document.querySelector('input[name="reinspect_result"]:checked')?.value || 'Pass';
  const inspector = document.getElementById('reinspectInspector').value.trim();
  const remarks = document.getElementById('reinspectRemarks').value.trim();
  const targetMachineStatus = document.getElementById('reinspectTargetStatus').value;

  if (!inspector) {
    showToast('error', 'Inspector Required', 'Please enter the QA inspector name.');
    return;
  }

  const payload = {
    reinspection_result: result,
    inspector_name: inspector,
    remarks: remarks,
    target_machine_status: targetMachineStatus
  };

  try {
    const res = await fetch(`/api/defects/${defectId}/reinspect`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();

    if (!res.ok) {
      showToast('error', 'Reinspection Failed', data.error || 'Server error.');
      return;
    }

    if (result === 'Pass') {
      showToast('success', 'Reinspection Passed', data.message);
    } else {
      showToast('error', 'Reinspection Failed', data.message);
    }

    closeModal('recordReinspectionModal');
    loadDefects();
  } catch (err) {
    showToast('error', 'Error', 'Failed to record reinspection result.');
  }
}

// ============================================================================
// Inspection History & Reports Logic
// ============================================================================

async function loadReports() {
  try {
    const resSummary = await fetch('/api/reports/summary');
    const summary = await resSummary.json();

    document.getElementById('repTotalInspections').textContent = summary.total_inspections;
    document.getElementById('repPassedInspections').textContent = summary.passed_inspections;
    document.getElementById('repFailedInspections').textContent = summary.failed_inspections;
    document.getElementById('repOpenDefects').textContent = summary.open_defects;
    document.getElementById('repResolvedDefects').textContent = summary.resolved_defects;
    document.getElementById('repPassRate').textContent = `${summary.pass_rate}%`;

    // Load Filtered Reports Table
    loadReportsTable();
  } catch (err) {
    showToast('error', 'Reports Error', 'Failed to retrieve reports summary.');
  }
}

async function loadReportsTable() {
  const result = document.getElementById('reportResultFilter')?.value || 'All';
  const machineType = document.getElementById('reportTypeFilter')?.value || 'All';
  const fromDate = document.getElementById('reportFromDate')?.value || '';
  const toDate = document.getElementById('reportToDate')?.value || '';

  try {
    const url = `/api/inspections?result=${encodeURIComponent(result)}&from_date=${encodeURIComponent(fromDate)}&to_date=${encodeURIComponent(toDate)}`;
    const res = await fetch(url);
    const inspections = await res.json();

    const tbody = document.getElementById('reportsTableBody');
    if (!tbody) return;

    // Filter machine type client-side if needed
    const filtered = machineType === 'All' ? inspections : inspections.filter(i => i.machine_type === machineType);

    if (filtered.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" class="empty-state">No matching records found for the selected criteria.</td></tr>`;
      return;
    }

    tbody.innerHTML = filtered.map(i => `
      <tr>
        <td><strong>${i.inspection_id}</strong></td>
        <td>
          <span class="machine-id-tag">${i.machine_id}</span>
          <div style="font-size: 11px; color: var(--text-muted);">${i.machine_name || ''}</div>
        </td>
        <td><span class="machine-type-tag">${i.machine_type || 'General'}</span></td>
        <td><span class="workstation-badge"><i class="fa-solid fa-wrench"></i> ${i.workstation}</span></td>
        <td>${i.inspection_date}</td>
        <td>${renderResultBadge(i.result)}</td>
        <td>${i.inspector_name}</td>
      </tr>
    `).join('');

  } catch (err) {
    showToast('error', 'Error', 'Failed to load report rows.');
  }
}

function exportReportsCSV() {
  const result = document.getElementById('reportResultFilter')?.value || 'All';
  const machineType = document.getElementById('reportTypeFilter')?.value || 'All';
  const fromDate = document.getElementById('reportFromDate')?.value || '';
  const toDate = document.getElementById('reportToDate')?.value || '';

  const query = new URLSearchParams({
    result: result,
    machine_type: machineType,
    from_date: fromDate,
    to_date: toDate
  });

  // Trigger download
  window.location.href = `/api/reports/export-csv?${query.toString()}`;
  showToast('info', 'Exporting CSV', 'Your inspection report is downloading.');
}

// ============================================================================
// Demo Data Reset Logic
// ============================================================================

async function triggerDemoReset(keepUserData) {
  try {
    const res = await fetch('/api/demo/reset', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ keep_user_data: keepUserData })
    });
    const result = await res.json();

    if (!res.ok) {
      showToast('error', 'Reset Failed', result.error || 'Server error');
      return;
    }

    showToast('success', 'Database Reset', result.message);
    closeModal('resetDemoModal');

    // Reload active page data
    setTimeout(() => {
      window.location.reload();
    }, 1200);

  } catch (err) {
    showToast('error', 'Error', 'Failed to reset demo dataset.');
  }
}

// ============================================================================
// Global Initialization
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
  initHeader();

  // Route-based initialization
  const path = window.location.pathname;

  if (path === '/' || path.includes('dashboard')) {
    loadDashboard();
  } else if (path.includes('machines')) {
    loadMachines();
  } else if (path.includes('tracking')) {
    loadTrackingData();
  } else if (path.includes('inspections')) {
    loadInspections();
  } else if (path.includes('defects')) {
    loadDefects();
  } else if (path.includes('reports')) {
    loadReports();
  }
});
