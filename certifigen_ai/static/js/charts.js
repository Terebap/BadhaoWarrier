// Advanced chart configurations and utilities
class ChartManager {
    constructor() {
        this.charts = new Map();
        this.init();
    }

    init() {
        this.registerChartTypes();
        this.initEventListeners();
    }

    registerChartTypes() {
        // Custom chart types can be registered here
        Chart.defaults.font.family = "'Inter', sans-serif";
        Chart.defaults.color = getComputedStyle(document.documentElement).getPropertyValue('--text-light');
    }

    initEventListeners() {
        // Theme change listener
        const observer = new MutationObserver((mutations) => {
            mutations.forEach((mutation) => {
                if (mutation.attributeName === 'data-theme') {
                    this.updateChartsTheme();
                }
            });
        });

        observer.observe(document.documentElement, {
            attributes: true,
            attributeFilter: ['data-theme']
        });
    }

    createChart(canvasId, config) {
        const ctx = document.getElementById(canvasId);
        if (!ctx) return null;

        const chart = new Chart(ctx, this.applyTheme(config));
        this.charts.set(canvasId, chart);
        return chart;
    }

    applyTheme(config) {
        const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
        const textColor = isDark ? '#f9fafb' : '#1f2937';
        const gridColor = isDark ? '#374151' : '#e5e7eb';
        
        // Deep clone config
        const themedConfig = JSON.parse(JSON.stringify(config));
        
        // Apply theme to scales
        if (themedConfig.options?.scales) {
            Object.keys(themedConfig.options.scales).forEach(scale => {
                themedConfig.options.scales[scale].grid = {
                    color: gridColor
                };
                themedConfig.options.scales[scale].ticks = {
                    color: textColor
                };
            });
        }

        // Apply theme to plugins
        if (themedConfig.options?.plugins?.legend) {
            themedConfig.options.plugins.legend.labels = {
                color: textColor
            };
        }

        return themedConfig;
    }

    updateChartsTheme() {
        this.charts.forEach((chart, canvasId) => {
            const newConfig = this.applyTheme(chart.config);
            chart.config = newConfig;
            chart.update('none');
        });
    }

    // Certificate statistics chart
    createCertificateStatsChart(canvasId, data) {
        return this.createChart(canvasId, {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [
                    {
                        label: 'Generated',
                        data: data.generated,
                        backgroundColor: 'rgba(99, 102, 241, 0.8)',
                        borderColor: '#6366f1',
                        borderWidth: 1
                    },
                    {
                        label: 'Sent',
                        data: data.sent,
                        backgroundColor: 'rgba(16, 185, 129, 0.8)',
                        borderColor: '#10b981',
                        borderWidth: 1
                    }
                ]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'top',
                    },
                    title: {
                        display: true,
                        text: 'Certificate Statistics'
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            precision: 0
                        }
                    }
                }
            }
        });
    }

    // Event distribution chart
    createEventDistributionChart(canvasId, data) {
        return this.createChart(canvasId, {
            type: 'pie',
            data: {
                labels: data.labels,
                datasets: [{
                    data: data.values,
                    backgroundColor: [
                        '#6366f1',
                        '#8b5cf6',
                        '#a855f7',
                        '#c084fc',
                        '#d946ef'
                    ],
                    borderWidth: 2,
                    borderColor: '#fff'
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'right',
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const label = context.label || '';
                                const value = context.raw || 0;
                                const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                const percentage = Math.round((value / total) * 100);
                                return `${label}: ${value} (${percentage}%)`;
                            }
                        }
                    }
                }
            }
        });
    }

    // Performance metrics chart
    createPerformanceChart(canvasId, data) {
        return this.createChart(canvasId, {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [
                    {
                        label: 'Generation Time (ms)',
                        data: data.generationTimes,
                        borderColor: '#6366f1',
                        backgroundColor: 'rgba(99, 102, 241, 0.1)',
                        tension: 0.4,
                        yAxisID: 'y'
                    },
                    {
                        label: 'Success Rate (%)',
                        data: data.successRates,
                        borderColor: '#10b981',
                        backgroundColor: 'rgba(16, 185, 129, 0.1)',
                        tension: 0.4,
                        yAxisID: 'y1'
                    }
                ]
            },
            options: {
                responsive: true,
                interaction: {
                    mode: 'index',
                    intersect: false,
                },
                scales: {
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        title: {
                            display: true,
                            text: 'Generation Time (ms)'
                        }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        title: {
                            display: true,
                            text: 'Success Rate (%)'
                        },
                        min: 0,
                        max: 100,
                        grid: {
                            drawOnChartArea: false,
                        },
                    }
                }
            }
        });
    }

    // Real-time update for charts
    updateChartData(chartId, newData) {
        const chart = this.charts.get(chartId);
        if (chart) {
            chart.data = newData;
            chart.update();
        }
    }

    // Export chart as image
    exportChartAsImage(chartId, filename = 'chart') {
        const chart = this.charts.get(chartId);
        if (chart) {
            const link = document.createElement('a');
            link.download = `${filename}.png`;
            link.href = chart.toBase64Image();
            link.click();
        }
    }

    // Destroy chart
    destroyChart(chartId) {
        const chart = this.charts.get(chartId);
        if (chart) {
            chart.destroy();
            this.charts.delete(chartId);
        }
    }

    // Animation helper
    animateValue(element, start, end, duration) {
        const range = end - start;
        const startTime = performance.now();
        
        function update(currentTime) {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            
            const current = start + (range * progress);
            element.textContent = Math.round(current).toLocaleString();
            
            if (progress < 1) {
                requestAnimationFrame(update);
            }
        }
        
        requestAnimationFrame(update);
    }
}

// Initialize chart manager
document.addEventListener('DOMContentLoaded', function() {
    window.chartManager = new ChartManager();
    
    // Example usage:
    // const certChart = chartManager.createCertificateStatsChart('myChart', {
    //     labels: ['Week 1', 'Week 2', 'Week 3', 'Week 4'],
    //     generated: [65, 59, 80, 81],
    //     sent: [45, 48, 70, 75]
    // });
});