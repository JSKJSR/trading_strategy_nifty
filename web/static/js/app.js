/**
 * Trading Backtesting Platform - Frontend Application
 */

const API_BASE_URL = 'http://localhost:5001/api';

function tradingApp() {
    return {
        activeTab: 'backtest',
        isLoading: false,
        errorMessage: '',
        successMessage: '',
        backtestResult: null,
        dataStats: null,

        // Data loading specific states
        isLoadingData: false,
        dataErrorMessage: '',
        dataErrorType: '',
        dataSuccessMessage: '',
        downloadProgress: '',
        downloadPercentage: 0,
        downloadPreviewData: [],
        showFullDownloadOption: false,

        // Token refresh states
        showTokenRefresh: false,
        tokenInfo: {
            client_id: 'Loading...',
            access_token_masked: 'Loading...',
            token_generated_at: null,
            has_token: false
        },
        authCode: '',
        isRefreshingToken: false,
        tokenRefreshSuccess: false,
        tokenRefreshError: '',
        tokenRefreshMessage: '',

        backtestParams: {
            symbol: 'NIFTY50-INDEX',
            interval: '5',
            start_date: '2025-01-01',
            end_date: '2025-10-31',
            quantity: 1,
            lot_size: 50,
            max_trades_per_day: 3,
            max_sl_per_day: 2
        },

        dataParams: {
            downloadMode: 'full',
            symbols: [],
            resolution: '5',
            start_date: '',
            end_date: '',
            storage_path: null
        },

        equityCurveChart: null,
        dailyPnlChart: null,

        /**
         * Run backtest
         */
        async runBacktest() {
            this.isLoading = true;
            this.errorMessage = '';
            this.successMessage = '';

            try {
                const response = await fetch(`${API_BASE_URL}/backtest/run`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(this.backtestParams)
                });

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.error || 'Backtest failed');
                }

                this.backtestResult = data;
                this.successMessage = `Backtest completed successfully! Total trades: ${data.summary.total_trades}, P&L: ₹${this.formatNumber(data.summary.total_pnl)}`;

                // Auto-hide success message after 5 seconds
                setTimeout(() => {
                    this.successMessage = '';
                }, 5000);

            } catch (error) {
                console.error('Backtest error:', error);
                this.errorMessage = error.message || 'Failed to run backtest';
            } finally {
                this.isLoading = false;
            }
        },

        /**
         * Get default start date (Jan 1st of current year)
         */
        getDefaultStartDate() {
            const now = new Date();
            return `${now.getFullYear()}-01-01`;
        },

        /**
         * Get default end date (yesterday)
         */
        getDefaultEndDate() {
            const yesterday = new Date();
            yesterday.setDate(yesterday.getDate() - 1);
            return yesterday.toISOString().split('T')[0];
        },

        /**
         * Load token info from backend
         */
        async loadTokenInfo() {
            try {
                const response = await fetch(`${API_BASE_URL}/auth/token-info`);
                const data = await response.json();

                if (data.success) {
                    this.tokenInfo = data;
                }
            } catch (error) {
                console.error('Failed to load token info:', error);
                this.tokenInfo.client_id = 'Error loading';
                this.tokenInfo.access_token_masked = 'Error loading';
            }
        },

        /**
         * Format token timestamp for display
         */
        formatTokenTime(isoString) {
            if (!isoString) return 'Never';
            const date = new Date(isoString);
            const now = new Date();
            const diffMs = now - date;
            const diffMins = Math.floor(diffMs / 60000);
            const diffHours = Math.floor(diffMins / 60);
            const diffDays = Math.floor(diffHours / 24);

            if (diffMins < 1) return 'Just now';
            if (diffMins < 60) return `${diffMins} minute${diffMins > 1 ? 's' : ''} ago`;
            if (diffHours < 24) return `${diffHours} hour${diffHours > 1 ? 's' : ''} ago`;
            return `${diffDays} day${diffDays > 1 ? 's' : ''} ago`;
        },

        /**
         * Open Fyers authorization URL in new window
         */
        async openAuthUrl() {
            try {
                const response = await fetch(`${API_BASE_URL}/auth/get-auth-url`);
                const data = await response.json();

                if (data.success) {
                    // Open auth URL in new window
                    window.open(data.auth_url, '_blank', 'width=800,height=600');
                    this.tokenRefreshError = '';
                } else {
                    this.tokenRefreshError = data.error || 'Failed to get authorization URL';
                }
            } catch (error) {
                console.error('Error getting auth URL:', error);
                this.tokenRefreshError = 'Failed to connect to server';
            }
        },

        /**
         * Submit authorization code to generate new token
         */
        async submitAuthCode() {
            if (!this.authCode) {
                this.tokenRefreshError = 'Please enter the authorization code';
                return;
            }

            this.isRefreshingToken = true;
            this.tokenRefreshSuccess = false;
            this.tokenRefreshError = '';
            this.tokenRefreshMessage = '';

            try {
                const response = await fetch(`${API_BASE_URL}/auth/refresh-token`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        auth_code: this.authCode
                    })
                });

                const data = await response.json();

                if (data.success) {
                    this.tokenRefreshSuccess = true;
                    this.tokenRefreshMessage = data.message || 'Token refreshed successfully!';

                    if (data.user) {
                        this.tokenRefreshMessage += ` (User: ${data.user.name})`;
                    }

                    // Reload token info
                    await this.loadTokenInfo();

                    // Clear auth code
                    this.authCode = '';

                    // Auto-hide success message and token refresh section after 5 seconds
                    setTimeout(() => {
                        this.tokenRefreshSuccess = false;
                        this.showTokenRefresh = false;
                    }, 5000);
                } else {
                    this.tokenRefreshError = data.error || 'Failed to refresh token';
                }
            } catch (error) {
                console.error('Error refreshing token:', error);
                this.tokenRefreshError = 'Network error. Please try again.';
            } finally {
                this.isRefreshingToken = false;
            }
        },

        /**
         * Download data (full or incremental)
         */
        async downloadData() {
            // Validate symbols selection
            if (this.dataParams.symbols.length === 0) {
                this.dataErrorMessage = 'Please select at least one instrument';
                this.dataErrorType = 'Validation Error';
                return;
            }

            this.isLoadingData = true;
            this.dataErrorMessage = '';
            this.dataErrorType = '';
            this.dataSuccessMessage = '';
            this.downloadPreviewData = [];
            this.showFullDownloadOption = false;
            this.downloadProgress = 'Initializing...';
            this.downloadPercentage = 0;

            try {
                const endpoint = this.dataParams.downloadMode === 'full'
                    ? `${API_BASE_URL}/data/download-full`
                    : `${API_BASE_URL}/data/download-incremental`;

                const payload = {
                    symbols: this.dataParams.symbols,
                    resolution: this.dataParams.resolution,
                    storage_path: this.dataParams.storage_path || null
                };

                // Add dates for full download
                if (this.dataParams.downloadMode === 'full') {
                    payload.start_date = this.dataParams.start_date;
                    payload.end_date = this.dataParams.end_date;
                }

                this.downloadProgress = 'Connecting to Fyers API...';
                this.downloadPercentage = 10;

                const response = await fetch(endpoint, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(payload)
                });

                const data = await response.json();

                if (!response.ok || !data.success) {
                    // Extract error from first failed result if available
                    if (data.results && data.results.length > 0) {
                        const firstError = data.results.find(r => !r.success && r.error);
                        if (firstError) {
                            // Use error info from the first failed result
                            this.handleDownloadError({
                                error: firstError.error,
                                error_type: firstError.error_type,
                                message: firstError.error
                            }, response.status);
                            return;
                        }
                    }
                    this.handleDownloadError(data, response.status);
                    return;
                }

                // Process results
                this.downloadPercentage = 100;
                this.downloadProgress = 'Download complete!';

                // Extract preview data from first successful result
                let previewData = [];
                let totalRecords = 0;

                if (data.results && data.results.length > 0) {
                    for (const result of data.results) {
                        if (result.success && result.data_preview) {
                            previewData = result.data_preview;
                            break;
                        }
                        if (result.records) {
                            totalRecords += result.records;
                        }
                    }
                }

                this.downloadPreviewData = previewData;

                // Build success message
                const successCount = data.successful || 0;
                const failedCount = data.failed || 0;

                this.dataSuccessMessage = `Download completed! ` +
                    `${successCount} instrument(s) successful, ` +
                    `${failedCount} failed. ` +
                    `Total records: ${totalRecords.toLocaleString()}`;

                // Refresh data stats
                await this.fetchDataStats();

                // Auto-hide success message after 8 seconds
                setTimeout(() => {
                    this.dataSuccessMessage = '';
                }, 8000);

            } catch (error) {
                console.error('Download error:', error);
                this.dataErrorMessage = error.message || 'Network error occurred. Please check your internet connection.';
                this.dataErrorType = 'Network Error';
            } finally {
                this.isLoadingData = false;
            }
        },

        /**
         * Handle download errors with specific error types
         */
        handleDownloadError(data, statusCode) {
            const errorType = data.error_type || 'unknown';

            switch (errorType) {
                case 'auth_missing':
                case 'auth_invalid':
                case 'auth_error':
                    this.dataErrorType = 'Authentication Error';
                    this.dataErrorMessage = data.message || 'Fyers access token is expired or invalid. Please click "Refresh Token" above to get a new token.';
                    // Auto-show token refresh section
                    this.showTokenRefresh = true;
                    break;

                case 'rate_limit':
                    this.dataErrorType = 'Rate Limit Exceeded';
                    this.dataErrorMessage = data.message || 'API rate limit exceeded. Please wait a few minutes and try again.';
                    break;

                case 'network_error':
                    this.dataErrorType = 'Network Error';
                    this.dataErrorMessage = data.message || 'Network connection error. Please check your internet connection and try again.';
                    break;

                case 'no_existing_data':
                    this.dataErrorType = 'No Existing Data';
                    this.dataErrorMessage = data.message || 'No existing data found for selected instruments. Please use Full Download first.';
                    this.showFullDownloadOption = true;
                    break;

                case 'invalid_symbol':
                    this.dataErrorType = 'Invalid Symbol';
                    this.dataErrorMessage = data.message || 'One or more selected symbols are invalid.';
                    break;

                case 'no_data':
                    this.dataErrorType = 'No Data Available';
                    this.dataErrorMessage = data.message || 'No data received from Fyers API. The market may be closed or data may not be available for the selected date range.';
                    break;

                default:
                    this.dataErrorType = 'Server Error';
                    this.dataErrorMessage = data.message || data.error || 'An unexpected error occurred during download.';
            }
        },

        /**
         * Retry download after error
         */
        async retryDownload() {
            this.dataErrorMessage = '';
            this.dataErrorType = '';
            this.showFullDownloadOption = false;
            await this.downloadData();
        },

        /**
         * Switch to full download mode (from incremental error)
         */
        switchToFullDownload() {
            this.dataParams.downloadMode = 'full';
            this.dataErrorMessage = '';
            this.dataErrorType = '';
            this.showFullDownloadOption = false;
        },

        /**
         * Fetch data statistics
         */
        async fetchDataStats() {
            try {
                const response = await fetch(`${API_BASE_URL}/data/stats`);
                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.error || 'Failed to fetch stats');
                }

                this.dataStats = data;

            } catch (error) {
                console.error('Stats fetch error:', error);
                this.errorMessage = error.message || 'Failed to fetch data statistics';
            }
        },

        /**
         * Render equity curve chart
         */
        renderEquityCurveChart() {
            const ctx = document.getElementById('equityCurveChart');
            if (!ctx || !this.backtestResult) return;

            // Destroy existing chart
            if (this.equityCurveChart) {
                this.equityCurveChart.destroy();
            }

            // Calculate cumulative P&L
            const trades = this.backtestResult.trades || [];
            const equityData = [];
            let cumulativePnl = 0;

            trades.forEach(trade => {
                cumulativePnl += trade.pnl;
                equityData.push({
                    x: trade.exit_time,
                    y: cumulativePnl
                });
            });

            this.equityCurveChart = new Chart(ctx, {
                type: 'line',
                data: {
                    datasets: [{
                        label: 'Cumulative P&L (₹)',
                        data: equityData,
                        borderColor: '#667eea',
                        backgroundColor: 'rgba(102, 126, 234, 0.1)',
                        borderWidth: 3,
                        fill: true,
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'top'
                        },
                        tooltip: {
                            mode: 'index',
                            intersect: false,
                            callbacks: {
                                label: function(context) {
                                    return 'P&L: ₹' + context.parsed.y.toLocaleString('en-IN', {
                                        minimumFractionDigits: 2,
                                        maximumFractionDigits: 2
                                    });
                                }
                            }
                        }
                    },
                    scales: {
                        x: {
                            type: 'time',
                            time: {
                                unit: 'day'
                            },
                            title: {
                                display: true,
                                text: 'Date'
                            }
                        },
                        y: {
                            title: {
                                display: true,
                                text: 'Cumulative P&L (₹)'
                            },
                            ticks: {
                                callback: function(value) {
                                    return '₹' + value.toLocaleString('en-IN');
                                }
                            }
                        }
                    }
                }
            });
        },

        /**
         * Render daily P&L chart
         */
        renderDailyPnlChart() {
            const ctx = document.getElementById('dailyPnlChart');
            if (!ctx || !this.backtestResult) return;

            // Destroy existing chart
            if (this.dailyPnlChart) {
                this.dailyPnlChart.destroy();
            }

            // Group trades by day
            const trades = this.backtestResult.trades || [];
            const dailyPnl = {};

            trades.forEach(trade => {
                const date = trade.date;
                if (!dailyPnl[date]) {
                    dailyPnl[date] = 0;
                }
                dailyPnl[date] += trade.pnl;
            });

            const dates = Object.keys(dailyPnl).sort();
            const pnlValues = dates.map(date => dailyPnl[date]);
            const colors = pnlValues.map(pnl => pnl >= 0 ? '#38ef7d' : '#ff6a00');

            this.dailyPnlChart = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: dates,
                    datasets: [{
                        label: 'Daily P&L (₹)',
                        data: pnlValues,
                        backgroundColor: colors,
                        borderColor: colors,
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'top'
                        },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    return 'P&L: ₹' + context.parsed.y.toLocaleString('en-IN', {
                                        minimumFractionDigits: 2,
                                        maximumFractionDigits: 2
                                    });
                                }
                            }
                        }
                    },
                    scales: {
                        x: {
                            title: {
                                display: true,
                                text: 'Date'
                            }
                        },
                        y: {
                            title: {
                                display: true,
                                text: 'Daily P&L (₹)'
                            },
                            ticks: {
                                callback: function(value) {
                                    return '₹' + value.toLocaleString('en-IN');
                                }
                            }
                        }
                    }
                }
            });
        },

        /**
         * Format number with thousands separator
         */
        formatNumber(num) {
            if (num === null || num === undefined) return '0.00';
            return parseFloat(num).toLocaleString('en-IN', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            });
        },

        /**
         * Watch for tab changes to render charts
         */
        init() {
            // Set default dates
            this.dataParams.start_date = this.getDefaultStartDate();
            this.dataParams.end_date = this.getDefaultEndDate();

            this.$watch('activeTab', (newTab) => {
                if (newTab === 'results' && this.backtestResult) {
                    // Delay chart rendering to ensure DOM is ready
                    setTimeout(() => {
                        this.renderEquityCurveChart();
                        this.renderDailyPnlChart();
                    }, 100);
                }

                if (newTab === 'data') {
                    // Load token info when switching to data tab
                    this.loadTokenInfo();
                }
            });

            // Load initial data stats
            this.fetchDataStats();

            // Load token info on init
            this.loadTokenInfo();
        }
    }
}
