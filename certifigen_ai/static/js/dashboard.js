// Dashboard specific functionality
class Dashboard {
    constructor() {
        this.init();
    }

    init() {
        this.initCharts();
        this.initEventHandlers();
        this.loadDashboardData();
        this.initFileUpload();
        this.initModals();
    }

    initCharts() {
        // Certificate Generation Chart
        const certCtx = document.getElementById('certificatesChart');
        if (certCtx) {
            this.certificatesChart = new Chart(certCtx, {
                type: 'line',
                data: {
                    labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
                    datasets: [{
                        label: 'Certificates Generated',
                        data: [65, 59, 80, 81, 56, 55],
                        borderColor: '#6366f1',
                        backgroundColor: 'rgba(99, 102, 241, 0.1)',
                        tension: 0.4,
                        fill: true
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            position: 'top',
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });
        }

        // Event Status Chart
        const eventCtx = document.getElementById('eventsChart');
        if (eventCtx) {
            this.eventsChart = new Chart(eventCtx, {
                type: 'doughnut',
                data: {
                    labels: ['Completed', 'Active', 'Draft', 'Cancelled'],
                    datasets: [{
                        data: [45, 25, 20, 10],
                        backgroundColor: [
                            '#10b981',
                            '#6366f1',
                            '#f59e0b',
                            '#ef4444'
                        ]
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            position: 'bottom',
                        }
                    }
                }
            });
        }
    }

    initEventHandlers() {
        // Sidebar toggle
        const sidebarToggle = document.getElementById('sidebarToggle');
        if (sidebarToggle) {
            sidebarToggle.addEventListener('click', () => this.toggleSidebar());
        }

        // Mobile menu
        const mobileMenuBtn = document.querySelector('.mobile-menu-btn');
        if (mobileMenuBtn) {
            mobileMenuBtn.addEventListener('click', () => this.toggleMobileMenu());
        }

        // Refresh data
        const refreshBtn = document.getElementById('refreshData');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => this.loadDashboardData());
        }

        // Export buttons
        const exportBtns = document.querySelectorAll('.export-btn');
        exportBtns.forEach(btn => {
            btn.addEventListener('click', (e) => this.handleExport(e));
        });
    }

    initFileUpload() {
        const uploadArea = document.getElementById('uploadArea');
        const fileInput = document.getElementById('participantFile');
        
        if (uploadArea && fileInput) {
            // Click handler
            uploadArea.addEventListener('click', () => fileInput.click());
            
            // Drag and drop
            uploadArea.addEventListener('dragover', (e) => {
                e.preventDefault();
                uploadArea.classList.add('dragover');
            });
            
            uploadArea.addEventListener('dragleave', () => {
                uploadArea.classList.remove('dragover');
            });
            
            uploadArea.addEventListener('drop', (e) => {
                e.preventDefault();
                uploadArea.classList.remove('dragover');
                
                const files = e.dataTransfer.files;
                if (files.length > 0) {
                    fileInput.files = files;
                    this.handleFileUpload(files[0]);
                }
            });
            
            // File input change
            fileInput.addEventListener('change', (e) => {
                if (e.target.files.length > 0) {
                    this.handleFileUpload(e.target.files[0]);
                }
            });
        }
    }

    initModals() {
        // Close modals
        const closeButtons = document.querySelectorAll('.modal-close, [data-dismiss="modal"]');
        closeButtons.forEach(btn => {
            btn.addEventListener('click', () => this.closeModal(btn.closest('.modal')));
        });

        // Close modal on backdrop click
        const modals = document.querySelectorAll('.modal');
        modals.forEach(modal => {
            modal.addEventListener('click', (e) => {
                if (e.target === modal) {
                    this.closeModal(modal);
                }
            });
        });

        // ESC key to close modal
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                const openModal = document.querySelector('.modal.show');
                if (openModal) {
                    this.closeModal(openModal);
                }
            }
        });
    }

    async handleFileUpload(file) {
        if (!file) return;

        const eventId = document.getElementById('eventId')?.value;
        if (!eventId) {
            EventEye.showNotification('Please select an event first', 'error');
            return;
        }

        // Validate file type
        if (!file.name.endsWith('.csv')) {
            EventEye.showNotification('Please upload a CSV file', 'error');
            return;
        }

        try {
            EventEye.showLoading();
            
            const result = await EventEye.uploadFile('/api/upload_participants', file, { event_id: eventId });
            
            if (result.success) {
                EventEye.showNotification(`Successfully uploaded ${result.total} participants`, 'success');
                this.displayUploadResults(result.results);
                this.updateParticipantList(eventId);
            }
        } catch (error) {
            console.error('Upload error:', error);
        } finally {
            EventEye.hideLoading();
        }
    }

    displayUploadResults(results) {
        const resultsContainer = document.getElementById('uploadResults');
        if (!resultsContainer) return;

        resultsContainer.innerHTML = '';
        
        results.forEach((result, index) => {
            const resultItem = document.createElement('div');
            resultItem.className = `participant-item ${result.is_valid ? '' : 'error'}`;
            
            resultItem.innerHTML = `
                <div class="participant-info">
                    <div class="participant-avatar">
                        ${result.verified_name.charAt(0).toUpperCase()}
                    </div>
                    <div class="participant-details">
                        <h4>${result.verified_name}</h4>
                        <p>${result.email}</p>
                        ${!result.is_valid ? 
                            `<small style="color: var(--danger);">Issues: ${result.issues.join(', ')}</small>` : 
                            '<small style="color: var(--success);">✓ Verified</small>'
                        }
                    </div>
                </div>
                <div class="participant-actions">
                    <span class="status-badge ${result.is_valid ? 'sent' : 'failed'}">
                        ${result.is_valid ? 'Valid' : 'Invalid'}
                    </span>
                </div>
            `;
            
            resultsContainer.appendChild(resultItem);
        });
    }

    async updateParticipantList(eventId) {
        try {
            const response = await EventEye.apiCall(`/api/event/${eventId}/participants`);
            this.renderParticipantList(response.participants);
        } catch (error) {
            console.error('Error fetching participants:', error);
        }
    }

    renderParticipantList(participants) {
        const container = document.getElementById('participantList');
        if (!container) return;

        container.innerHTML = '';

        participants.forEach(participant => {
            const item = document.createElement('div');
            item.className = 'participant-item';
            
            item.innerHTML = `
                <div class="participant-info">
                    <div class="participant-avatar">
                        ${participant.participant_name.charAt(0).toUpperCase()}
                    </div>
                    <div class="participant-details">
                        <h4>${participant.participant_name}</h4>
                        <p>${participant.participant_email}</p>
                    </div>
                </div>
                <div class="participant-actions">
                    <span class="status-badge ${participant.status}">
                        ${participant.status}
                    </span>
                    <button class="btn btn-small" onclick="dashboard.downloadCertificate('${participant.certificate_id}')">
                        <i class="fas fa-download"></i>
                    </button>
                </div>
            `;
            
            container.appendChild(item);
        });
    }

    async generateCertificates(eventId) {
        if (!confirm('Are you sure you want to generate certificates for all participants? This may take a few minutes.')) {
            return;
        }

        try {
            EventEye.showLoading();
            
            const result = await EventEye.apiCall('/api/generate_certificates', {
                method: 'POST',
                body: JSON.stringify({ event_id: eventId })
            });
            
            if (result.success) {
                EventEye.showNotification(
                    `Successfully generated ${result.successful} out of ${result.total_processed} certificates`, 
                    'success'
                );
                this.updateParticipantList(eventId);
            }
        } catch (error) {
            console.error('Generation error:', error);
        } finally {
            EventEye.hideLoading();
        }
    }

    async downloadCertificate(certificateId) {
        try {
            window.open(`/download_certificate/${certificateId}`, '_blank');
        } catch (error) {
            EventEye.showNotification('Error downloading certificate', 'error');
        }
    }

    async loadDashboardData() {
        try {
            const data = await EventEye.apiCall('/api/dashboard/stats');
            this.updateDashboardStats(data);
            this.updateRecentActivity(data.recent_activity);
        } catch (error) {
            console.error('Error loading dashboard data:', error);
        }
    }

    updateDashboardStats(data) {
        // Update stat cards
        document.getElementById('totalEvents').textContent = EventEye.formatNumber(data.total_events);
        document.getElementById('totalCertificates').textContent = EventEye.formatNumber(data.total_certificates);
        document.getElementById('sentCertificates').textContent = EventEye.formatNumber(data.sent_certificates);
        
        // Calculate success rate
        const successRate = data.total_certificates > 0 ? 
            Math.round((data.sent_certificates / data.total_certificates) * 100) : 0;
        document.getElementById('successRate').textContent = `${successRate}%`;
    }

    updateRecentActivity(activities) {
        const container = document.getElementById('recentActivity');
        if (!container) return;

        container.innerHTML = '';

        activities.forEach(activity => {
            const item = document.createElement('div');
            item.className = 'activity-item';
            
            item.innerHTML = `
                <div class="activity-icon">
                    <i class="fas fa-${this.getActivityIcon(activity.status)}"></i>
                </div>
                <div class="activity-content">
                    <p class="activity-text">
                        Certificate for <strong>${activity.participant_name}</strong> 
                        was ${activity.status} for <strong>${activity.event_title}</strong>
                    </p>
                    <small class="activity-time">${this.formatTime(activity.time)}</small>
                </div>
            `;
            
            container.appendChild(item);
        });
    }

    getActivityIcon(status) {
        const icons = {
            sent: 'paper-plane',
            generated: 'certificate',
            failed: 'exclamation-triangle',
            downloaded: 'download'
        };
        return icons[status] || 'info-circle';
    }

    formatTime(timeString) {
        const time = new Date(timeString);
        const now = new Date();
        const diff = now - time;
        
        const minutes = Math.floor(diff / 60000);
        const hours = Math.floor(diff / 3600000);
        const days = Math.floor(diff / 86400000);
        
        if (minutes < 1) return 'Just now';
        if (minutes < 60) return `${minutes}m ago`;
        if (hours < 24) return `${hours}h ago`;
        return `${days}d ago`;
    }

    toggleSidebar() {
        const sidebar = document.querySelector('.sidebar');
        const mainContent = document.querySelector('.main-content-area');
        
        sidebar.classList.toggle('collapsed');
        mainContent.classList.toggle('expanded');
    }

    toggleMobileMenu() {
        const sidebar = document.querySelector('.sidebar');
        sidebar.classList.toggle('mobile-open');
    }

    showModal(modalId) {
        const modal = document.getElementById(modalId);
        if (modal) {
            modal.classList.add('show');
            document.body.style.overflow = 'hidden';
        }
    }

    closeModal(modal) {
        modal.classList.remove('show');
        document.body.style.overflow = '';
    }

    handleExport(e) {
        const format = e.target.dataset.format || 'csv';
        const type = e.target.dataset.type || 'certificates';
        
        EventEye.showNotification(`Exporting ${type} as ${format.toUpperCase()}...`, 'info');
        
        // Simulate export
        setTimeout(() => {
            EventEye.showNotification('Export completed successfully', 'success');
        }, 2000);
    }
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.dashboard = new Dashboard();
});