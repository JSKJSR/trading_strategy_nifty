"""
HTML Report Generator for Intraday Backtest Results

Generates a detailed, interactive HTML report with:
- Summary statistics
- Trade-by-trade breakdown
- Performance charts
- Visual indicators for wins/losses
"""

from typing import Dict, Any
from datetime import datetime, timezone, timedelta
import pandas as pd
from .intraday_backtester import IntradayBacktestResult


class HTMLReportGenerator:
    """Generates HTML reports for backtest results"""

    def __init__(self, result: IntradayBacktestResult):
        """
        Initialize report generator

        Args:
            result: IntradayBacktestResult object
        """
        self.result = result
        self.summary = result.summary()
        # IST is UTC+5:30
        self.ist_offset = timedelta(hours=5, minutes=30)

    def _to_ist(self, dt: datetime) -> datetime:
        """
        Convert UTC datetime to IST (Indian Standard Time)

        Args:
            dt: datetime object (assumed to be UTC)

        Returns:
            datetime object in IST
        """
        if dt is None:
            return None
        # If datetime is naive (no timezone info), assume it's UTC
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        # Convert to IST
        ist_dt = dt.astimezone(timezone(self.ist_offset))
        return ist_dt

    def generate_report(self, output_file: str) -> str:
        """
        Generate full HTML report

        Args:
            output_file: Path to save HTML file

        Returns:
            Path to generated report
        """
        html_content = self._build_html()

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return output_file

    def _build_html(self) -> str:
        """Build complete HTML document"""
        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Custom 5-Min Strategy Backtest Report</title>
    {self._get_styles()}
</head>
<body>
    <div class="container">
        {self._build_header()}
        {self._build_summary_section()}
        {self._build_performance_metrics()}
        {self._build_daily_summary()}
        {self._build_trades_table()}
        {self._build_footer()}
    </div>
    {self._get_scripts()}
</body>
</html>
"""
        return html

    def _get_styles(self) -> str:
        """Get CSS styles"""
        return """
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            color: #333;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 10px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
            overflow: hidden;
        }

        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }

        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }

        .header p {
            font-size: 1.1em;
            opacity: 0.9;
        }

        .section {
            padding: 30px;
        }

        .section-title {
            font-size: 1.8em;
            margin-bottom: 20px;
            color: #667eea;
            border-bottom: 3px solid #667eea;
            padding-bottom: 10px;
        }

        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }

        .metric-card {
            background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            transition: transform 0.3s;
        }

        .metric-card:hover {
            transform: translateY(-5px);
        }

        .metric-label {
            font-size: 0.9em;
            color: #666;
            margin-bottom: 8px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }

        .metric-value {
            font-size: 2em;
            font-weight: bold;
            color: #333;
        }

        .metric-value.positive {
            color: #10b981;
        }

        .metric-value.negative {
            color: #ef4444;
        }

        .summary-stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }

        .stat-item {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 6px;
            border-left: 4px solid #667eea;
        }

        .stat-label {
            font-size: 0.85em;
            color: #666;
            margin-bottom: 5px;
        }

        .stat-value {
            font-size: 1.5em;
            font-weight: bold;
            color: #333;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
            font-size: 0.95em;
        }

        thead {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }

        th {
            padding: 15px;
            text-align: left;
            font-weight: 600;
            text-transform: uppercase;
            font-size: 0.85em;
            letter-spacing: 0.5px;
        }

        tbody tr {
            border-bottom: 1px solid #e5e7eb;
            transition: background 0.2s;
        }

        tbody tr:hover {
            background: #f9fafb;
        }

        tbody tr.win-row {
            background: #ecfdf5;
        }

        tbody tr.loss-row {
            background: #fef2f2;
        }

        td {
            padding: 12px 15px;
        }

        .trade-direction {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 4px;
            font-weight: bold;
            font-size: 0.85em;
        }

        .direction-long {
            background: #dbeafe;
            color: #1e40af;
        }

        .direction-short {
            background: #fce7f3;
            color: #be185d;
        }

        .exit-reason {
            display: inline-block;
            padding: 4px 10px;
            border-radius: 4px;
            font-size: 0.8em;
            font-weight: 600;
        }

        .exit-target {
            background: #d1fae5;
            color: #065f46;
        }

        .exit-stoploss {
            background: #fee2e2;
            color: #991b1b;
        }

        .exit-eod {
            background: #e0e7ff;
            color: #3730a3;
        }

        .pnl-positive {
            color: #10b981;
            font-weight: bold;
        }

        .pnl-negative {
            color: #ef4444;
            font-weight: bold;
        }

        .footer {
            background: #f8f9fa;
            padding: 20px;
            text-align: center;
            color: #666;
            font-size: 0.9em;
        }

        .table-container {
            overflow-x: auto;
        }

        @media (max-width: 768px) {
            .metrics-grid {
                grid-template-columns: 1fr;
            }

            .header h1 {
                font-size: 1.8em;
            }

            table {
                font-size: 0.8em;
            }
        }
    </style>
"""

    def _build_header(self) -> str:
        """Build header section"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        return f"""
        <div class="header">
            <h1>📊 Custom 5-Minute Intraday Strategy</h1>
            <p>Backtest Report - Generated on {timestamp}</p>
        </div>
"""

    def _build_summary_section(self) -> str:
        """Build summary metrics section"""
        total_pnl = self.summary['total_pnl']
        pnl_class = 'positive' if total_pnl >= 0 else 'negative'
        pnl_sign = '+' if total_pnl >= 0 else ''

        return f"""
        <div class="section">
            <h2 class="section-title">Performance Summary</h2>
            <div class="metrics-grid">
                <div class="metric-card">
                    <div class="metric-label">Total P&L</div>
                    <div class="metric-value {pnl_class}">
                        {pnl_sign}₹{total_pnl:,.2f}
                    </div>
                </div>
                <div class="metric-card">
                    <div class="metric-label">Total Points</div>
                    <div class="metric-value {pnl_class}">
                        {pnl_sign}{self.summary['total_points']:,.2f}
                    </div>
                </div>
                <div class="metric-card">
                    <div class="metric-label">Total Trades</div>
                    <div class="metric-value">{self.summary['total_trades']}</div>
                </div>
                <div class="metric-card">
                    <div class="metric-label">Win Rate</div>
                    <div class="metric-value">{self.summary['win_rate']:.2f}%</div>
                </div>
            </div>
        </div>
"""

    def _build_performance_metrics(self) -> str:
        """Build detailed performance metrics"""
        return f"""
        <div class="section">
            <h2 class="section-title">Detailed Metrics</h2>
            <div class="summary-stats">
                <div class="stat-item">
                    <div class="stat-label">Winning Trades</div>
                    <div class="stat-value" style="color: #10b981;">
                        {self.summary['winning_trades']}
                    </div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">Losing Trades</div>
                    <div class="stat-value" style="color: #ef4444;">
                        {self.summary['losing_trades']}
                    </div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">Avg Win Points</div>
                    <div class="stat-value">{self.summary['avg_win_points']:.2f}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">Avg Loss Points</div>
                    <div class="stat-value">{self.summary['avg_loss_points']:.2f}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">Avg P&L per Trade</div>
                    <div class="stat-value">₹{self.summary['avg_pnl']:.2f}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">Max Drawdown</div>
                    <div class="stat-value">₹{self.summary['max_drawdown']:.2f}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">Profit Factor</div>
                    <div class="stat-value">{self.summary['profit_factor']:.2f}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">Target Hits</div>
                    <div class="stat-value">{self.summary['target_hits']}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">Stop Loss Hits</div>
                    <div class="stat-value">{self.summary['stop_loss_hits']}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">EOD Exits</div>
                    <div class="stat-value">{self.summary['eod_exits']}</div>
                </div>
            </div>
        </div>
"""

    def _build_daily_summary(self) -> str:
        """Build daily summary showing all trading days"""
        if not self.result.day_summaries:
            return ""

        # Count days with trades vs no trades
        days_with_trades = len([d for d in self.result.day_summaries if d['trades_count'] > 0])
        days_without_trades = len(self.result.day_summaries) - days_with_trades

        # Build rows for the table
        rows_html = ""
        for day in self.result.day_summaries:
            row_class = 'win-row' if day['trades_count'] > 0 else ''
            rows_html += f"""
                <tr class="{row_class}">
                    <td>{day['date']}</td>
                    <td>{day['total_candles']}</td>
                    <td>{day['reference_candle_number']}</td>
                    <td>{day['trades_count']}</td>
                    <td>{day['reason']}</td>
                </tr>
"""

        return f"""
        <div class="section">
            <h2 class="section-title">Daily Summary (All Trading Days)</h2>
            <div class="summary-stats" style="margin-bottom: 20px;">
                <div class="stat-item">
                    <div class="stat-label">Total Trading Days</div>
                    <div class="stat-value">{len(self.result.day_summaries)}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">Days with Trades</div>
                    <div class="stat-value" style="color: #10b981;">{days_with_trades}</div>
                </div>
                <div class="stat-item">
                    <div class="stat-label">Days without Trades</div>
                    <div class="stat-value" style="color: #666;">{days_without_trades}</div>
                </div>
            </div>
            <div class="table-container" style="max-height: 400px; overflow-y: auto;">
                <table>
                    <thead style="position: sticky; top: 0;">
                        <tr>
                            <th>Date</th>
                            <th>Total Candles</th>
                            <th>Reference Candle (n)</th>
                            <th>Trades</th>
                            <th>Reason</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows_html}
                    </tbody>
                </table>
            </div>
        </div>
"""

    def _build_trades_table(self) -> str:
        """Build trades table"""
        if not self.result.trades:
            return """
        <div class="section">
            <h2 class="section-title">Trade History</h2>
            <p>No trades executed.</p>
        </div>
"""

        trades_df = self.result.get_trades_dataframe()

        rows_html = ""
        for _, trade in trades_df.iterrows():
            row_class = 'win-row' if trade['pnl'] > 0 else 'loss-row'
            direction_class = 'direction-long' if trade['direction'] == 'LONG' else 'direction-short'

            exit_reason_class = ''
            if trade['exit_reason'] == 'TARGET':
                exit_reason_class = 'exit-target'
            elif trade['exit_reason'] == 'STOP_LOSS':
                exit_reason_class = 'exit-stoploss'
            else:
                exit_reason_class = 'exit-eod'

            pnl_class = 'pnl-positive' if trade['pnl'] >= 0 else 'pnl-negative'
            pnl_sign = '+' if trade['pnl'] >= 0 else ''

            # Convert timestamps to IST
            entry_time_ist = self._to_ist(trade['entry_time']) if pd.notna(trade['entry_time']) else None
            exit_time_ist = self._to_ist(trade['exit_time']) if pd.notna(trade['exit_time']) else None

            entry_time_str = entry_time_ist.strftime('%H:%M:%S') if entry_time_ist else 'N/A'
            exit_time_str = exit_time_ist.strftime('%H:%M:%S') if exit_time_ist else 'N/A'

            ref_candle = trade['reference_candle_number'] if pd.notna(trade.get('reference_candle_number')) else 'N/A'
            entry_candle = trade['entry_candle_number'] if pd.notna(trade.get('entry_candle_number')) else 'N/A'
            exit_candle = trade['exit_candle_number'] if pd.notna(trade.get('exit_candle_number')) else 'N/A'

            open_price = trade['open_price'] if pd.notna(trade.get('open_price')) else 0
            strike_price = trade['strike_price'] if pd.notna(trade.get('strike_price')) else 0

            rows_html += f"""
                <tr class="{row_class}">
                    <td>{trade['trade_id']}</td>
                    <td>{trade['date']}</td>
                    <td><span class="trade-direction {direction_class}">{trade['direction']}</span></td>
                    <td>₹{open_price:.2f}</td>
                    <td>{ref_candle}</td>
                    <td>{entry_candle}</td>
                    <td>{entry_time_str}</td>
                    <td>₹{trade['entry_price']:.2f}</td>
                    <td>₹{strike_price:.0f}</td>
                    <td>₹{trade['stop_loss']:.2f}</td>
                    <td>₹{trade['target']:.2f}</td>
                    <td>{exit_candle}</td>
                    <td>{exit_time_str}</td>
                    <td>₹{trade['exit_price']:.2f}</td>
                    <td><span class="exit-reason {exit_reason_class}">{trade['exit_reason']}</span></td>
                    <td class="{pnl_class}">{pnl_sign}{trade['points']:.2f}</td>
                    <td class="{pnl_class}">{pnl_sign}₹{trade['pnl']:.2f}</td>
                </tr>
"""

        return f"""
        <div class="section">
            <h2 class="section-title">Trade History ({len(trades_df)} Trades)</h2>
            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Date</th>
                            <th>Direction</th>
                            <th>Open Price</th>
                            <th>Ref Candle</th>
                            <th>Entry Candle</th>
                            <th>Entry Time (IST)</th>
                            <th>Entry Price</th>
                            <th>Strike Price</th>
                            <th>Stop Loss</th>
                            <th>Target</th>
                            <th>Exit Candle</th>
                            <th>Exit Time (IST)</th>
                            <th>Exit Price</th>
                            <th>Exit Reason</th>
                            <th>Points</th>
                            <th>P&L</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows_html}
                    </tbody>
                </table>
            </div>
        </div>
"""

    def _build_footer(self) -> str:
        """Build footer"""
        return f"""
        <div class="footer">
            <p>Report generated by Custom 5-Min Intraday Strategy Backtester</p>
            <p>© {datetime.now().year} - For educational and analysis purposes only</p>
        </div>
"""

    def _get_scripts(self) -> str:
        """Get JavaScript (if needed for interactivity)"""
        return """
    <script>
        // Add any interactive features here
        console.log('Backtest report loaded successfully');
    </script>
"""
