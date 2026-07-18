import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import time
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from ibapi.client import EClient
from ibapi.wrapper import EWrapper
from ibapi.contract import Contract
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings("ignore")

#request the data and store the data from the server

class IBApp(EWrapper, EClient): 
    
    def __init__(self):
        EClient.__init__(self, self) 
        self.connected = False
        self.historical_data={} #empty dictionary to store data from server
        
    def error(self, reqID, errorCode, errorString, *args ):
        if errorCode == 2176 and "fractional share" in errorString.lower():
            return
        print(f"Reqid: {reqID}| Error: {errorCode}| Msg: {errorString}")
        if args:
            print(f"Additional error information {args}")
    
    def nextValidId (self, orderID):
        self.connected = True
        print("Connected to IB")
        
    def historicalData(self, reqId, bar):
        if reqId not in self.historical_data:
            self.historical_data[reqId]=[] #if the reqID not in the dictionary create new entry with reqID as key and empty list as value
        self.historical_data[reqId].append({
            "date": bar.date,
            "open": bar.open,
            "high": bar.high,
            "low": bar.low,
            "close": bar.close,
            "volume": bar.volume
            
        })
    
    def historicalDataEnd(self, reqId, start, end):
        print(f"Historical data recived for reqId: {reqId}")
    
#
class GBMForecastDashboard:
    
    def __init__(self, root):
        #main window    
        self.root = root
        self.root.title("GBM Monte Carlo Forecaster")
        self.root.geometry("1600x1000")
        
        #data storage
        self.stock_data = None
        self.ticker = None
        self.ib_app = IBApp()
        self.connected = False
        self.setup_ui()
    
    def create_equity_contract(self,symbol):
        contract = Contract()
        contract.symbol = symbol.upper()
        contract.secType = "STK"
        contract.exchange = "SMART"
        contract.currency = "USD"
        return contract
    
    def connect_ib(self):
        try:
            host = self.host_var.get()
            port = int(self.port_var.get())

            self.ib_app.connect(host, port, 0)
            api_thread = threading.Thread(target=self.ib_app.run, daemon=True)
            api_thread.start()

            for i in range(50):  # wait up to ~5 seconds
                if self.ib_app.connected:
                    break
                time.sleep(0.1)

            if self.ib_app.connected:
                self.connected = True
                self.connect_btn.config(state="disabled")
                self.disconnect_btn.config(state="normal")
                self.run_btn.config(state="normal")
            else:
                messagebox.showerror("Connection Failed", "Could not connect within 5 seconds. Is TWS/Gateway running?")

        except Exception as e:
            messagebox.showerror("Connection Error", str(e))

    def disconnect_ib(self):
        self.ib_app.disconnect()
        self.connected = False
        self.ib_app.connected = False
        self.connect_btn.config(state="normal")
        self.disconnect_btn.config(state="disabled")
        self.run_btn.config(state="disabled")
    
    def setup_ui(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(3, weight=1)
        
        connection_frame = ttk.LabelFrame(main_frame, text=" Interactive Brokers Connection", padding="6")
        connection_frame.grid(row=0,column=0,columnspan=2, sticky=(tk.W, tk.E), pady=(0,10))
        
        ttk.Label(connection_frame, text="Host:").grid(row=0, column=0, padx=(0,5))
        self.host_var = tk.StringVar(value='127.0.0.1')
        ttk.Entry(connection_frame, textvariable=self.host_var, width=15).grid(row=0, column=1, padx=(0,10))
        
        ttk.Label(connection_frame, text="Port:").grid(row=0, column=2, padx=(0,5))
        self.port_var = tk.StringVar(value='7497')
        ttk.Entry(connection_frame, textvariable=self.port_var, width=15).grid(row=0, column=3, padx=(0,10))
        
        self.connect_btn = ttk.Button(connection_frame, text="Connect", command=self.connect_ib) # need to write self.connect_ib
        self.connect_btn.grid(row=0, column=4, padx=(0,10))
        
        self.disconnect_btn = ttk.Button(connection_frame, text="Disconnect", command=self.disconnect_ib, state="disabled") # need to write self.disconnect_ib
        self.disconnect_btn.grid(row=0, column=5)
        
        forecast_frame = ttk.LabelFrame(main_frame, text=" Forecast Parameters", padding="6")
        forecast_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0,10))

        ttk.Label(forecast_frame, text="Ticker:").grid(row=0, column=0, padx=(0,5))
        self.ticker_var = tk.StringVar(value='NVDA')
        self.ticker_entry = ttk.Entry(forecast_frame, textvariable=self.ticker_var, width=10)
        self.ticker_entry.grid(row=0, column=1, padx=(0,15))

        ttk.Label(forecast_frame, text="Forecast Horizon (days):").grid(row=0, column=2, padx=(0,5))
        self.horizon_var = tk.StringVar(value='30')
        self.horizon_entry = ttk.Entry(forecast_frame, textvariable=self.horizon_var, width=8)
        self.horizon_entry.grid(row=0, column=3, padx=(0,15))

        ttk.Label(forecast_frame, text="Lookback (days):").grid(row=0, column=4, padx=(0,5))
        self.lookback_var = tk.StringVar(value='504')
        self.lookback_entry = ttk.Entry(forecast_frame, textvariable=self.lookback_var, width=8)
        self.lookback_entry.grid(row=0, column=5, padx=(0,15))

        self.run_btn = ttk.Button(forecast_frame, text="Run Forecast", command=self.run_gbm_forecast, state="disabled")
        self.run_btn.grid(row=0, column=6, padx=(0,5))

        results_frame = ttk.LabelFrame(main_frame, text=" Forecast Results", padding="6")
        results_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0,10))

        ttk.Label(results_frame, text="Current Price (S₀):").grid(row=0, column=0, sticky=tk.W, padx=(0,5))
        self.s0_label = ttk.Label(results_frame, text="--", font=("TkDefaultFont", 10, "bold"))
        self.s0_label.grid(row=0, column=1, sticky=tk.W, padx=(0,20))

        ttk.Label(results_frame, text="Annualized Drift (μ):").grid(row=0, column=2, sticky=tk.W, padx=(0,5))
        self.mu_label = ttk.Label(results_frame, text="--", font=("TkDefaultFont", 10, "bold"))
        self.mu_label.grid(row=0, column=3, sticky=tk.W, padx=(0,20))

        ttk.Label(results_frame, text="Annualized Volatility (σ):").grid(row=0, column=4, sticky=tk.W, padx=(0,5))
        self.sigma_label = ttk.Label(results_frame, text="--", font=("TkDefaultFont", 10, "bold"))
        self.sigma_label.grid(row=0, column=5, sticky=tk.W)

        ttk.Label(results_frame, text="P(Positive Return):").grid(row=1, column=0, sticky=tk.W, padx=(0,5), pady=(8,0))
        self.prob_positive_label = ttk.Label(results_frame, text="--", font=("TkDefaultFont", 10, "bold"))
        self.prob_positive_label.grid(row=1, column=1, sticky=tk.W, padx=(0,20), pady=(8,0))

        ttk.Label(results_frame, text="Expected Return:").grid(row=1, column=2, sticky=tk.W, padx=(0,5), pady=(8,0))
        self.expected_return_label = ttk.Label(results_frame, text="--", font=("TkDefaultFont", 10, "bold"))
        self.expected_return_label.grid(row=1, column=3, sticky=tk.W, padx=(0,20), pady=(8,0))

        ttk.Label(results_frame, text="5% VaR:").grid(row=1, column=4, sticky=tk.W, padx=(0,5), pady=(8,0))
        self.var_label = ttk.Label(results_frame, text="--", font=("TkDefaultFont", 10, "bold"))
        self.var_label.grid(row=1, column=5, sticky=tk.W, pady=(8,0))
        
        #Chart for GBM
        chart_frame = ttk.LabelFrame(main_frame, text=" GBM Simulation", padding="6")
        chart_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0,10))
        chart_frame.columnconfigure(0, weight=1)
        chart_frame.rowconfigure(0, weight=1)
        

        self.fig, (self.ax_fan, self.ax_hist) = plt.subplots(1, 2, figsize=(14, 5)) #ax_fan show the actual simulated paths fanning out over time
        self.fig.tight_layout(pad=3) #ax_hist shows a histogram of just the final simulated prices/distirbution shape

        self.canvas = FigureCanvasTkAgg(self.fig, master=chart_frame)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
    def plot_gbm_results(self, paths, S0):
        self.ax_fan.clear()
        self.ax_hist.clear()

        n_display = min(200, paths.shape[0])
        for i in range(n_display):
            self.ax_fan.plot(paths[i], color='steelblue', alpha=0.05, linewidth=0.8)

        mean_path = paths.mean(axis=0)
        self.ax_fan.plot(mean_path, color='darkorange', linewidth=2, label='Mean Path')
        self.ax_fan.axhline(S0, color='gray', linestyle='--', linewidth=1, label='Starting Price')
        self.ax_fan.set_title("Simulated GBM Price Paths")
        self.ax_fan.set_xlabel("Trading Days Forward")
        self.ax_fan.set_ylabel("Price ($)")
        self.ax_fan.legend()

        final_prices = paths[:, -1]
        self.ax_hist.hist(final_prices, bins=50, color='steelblue', edgecolor='white')
        self.ax_hist.axvline(S0, color='gray', linestyle='--', linewidth=1, label='Starting Price')
        self.ax_hist.axvline(final_prices.mean(), color='darkorange', linewidth=2, label='Mean Final Price')
        self.ax_hist.set_title("Distribution of Simulated Final Prices")
        self.ax_hist.set_xlabel("Price ($)")
        self.ax_hist.set_ylabel("Frequency")
        self.ax_hist.legend()

        self.canvas.draw()
        
    def run_gbm_forecast(self):
            if not self.connected or not self.ib_app.connected:
                messagebox.showerror("Error", "Not connected to Interactive Brokers")
                return

            try:
                ticker = self.ticker_var.get().strip().upper()
                forecast_days = int(self.horizon_var.get())
                lookback_days = int(self.lookback_var.get())
            except ValueError:
                messagebox.showerror("Input Error", "Horizon and lookback must be whole numbers")
                return

            self.ib_app.historical_data = {}  # clear stale data from any previous run

            contract = self.create_equity_contract(ticker)
            self.ib_app.reqHistoricalData(
                reqId=1,
                contract=contract,
                endDateTime='',
                durationStr=f'{lookback_days} D',
                barSizeSetting='1 day',
                whatToShow='TRADES',
                useRTH=1,
                formatDate=1,
                keepUpToDate=False,
                chartOptions=[]
            )

            start_time = time.time()
            while 1 not in self.ib_app.historical_data and (time.time() - start_time) < 15:
                time.sleep(0.1)
                self.root.update()

            if 1 not in self.ib_app.historical_data:
                messagebox.showerror("Error", "No historical data received within 15 seconds")
                return

            stock_data = pd.DataFrame(self.ib_app.historical_data[1])
            stock_data['date'] = pd.to_datetime(stock_data['date'])
            stock_data.set_index('date', inplace=True)
            stock_data.sort_index(inplace=True)   # ensures the last row is truly the most recent bar

            S0 = stock_data['close'].iloc[-1]

            simulator = GBMSimulator(stock_data['close'])
            mu, sigma = simulator.estimate_parameters()
            paths = simulator.simulate(S0, forecast_days)
            stats = simulator.summary_stats()

            self.s0_label.config(text=f"${S0:.2f}")
            self.mu_label.config(text=f"{mu:.2%}")
            self.sigma_label.config(text=f"{sigma:.2%}")
            self.prob_positive_label.config(text=f"{stats['prob_positive']:.1%}")
            self.expected_return_label.config(text=f"{stats['expected_return']:.2%}")
            self.var_label.config(text=f"{stats['var_5']:.2%}")

            self.plot_gbm_results(paths, S0)

class GBMSimulator:
    """
    Encapsulates GBM parameter estimation and Monte Carlo path
    simulation for a single underlying's historical price series.
    """

    def __init__(self, price_series, trading_days_per_year=252):
        self.price_series = price_series
        self.trading_days_per_year = trading_days_per_year
        self.mu = None
        self.sigma = None
        self.paths = None

    def estimate_parameters(self):
        log_returns = np.log(self.price_series / self.price_series.shift(1)).dropna()
        daily_mu = log_returns.mean()
        daily_sigma = log_returns.std()

        self.mu = daily_mu * self.trading_days_per_year
        self.sigma = daily_sigma * np.sqrt(self.trading_days_per_year)
        return self.mu, self.sigma

    def simulate(self, S0, days, n_simulations=10000, seed=None):
        if self.mu is None or self.sigma is None:
            raise ValueError("Call estimate_parameters() before simulate().")

        rng = np.random.default_rng(seed)
        dt = 1 / self.trading_days_per_year
        paths = np.zeros((n_simulations, days + 1))
        paths[:, 0] = S0

        for t in range(1, days + 1):
            Z = rng.standard_normal(n_simulations)
            paths[:, t] = paths[:, t - 1] * np.exp(
                (self.mu - 0.5 * self.sigma**2) * dt + self.sigma * np.sqrt(dt) * Z
            )

        self.paths = paths
        return paths

    def summary_stats(self):
        if self.paths is None:
            raise ValueError("Call simulate() before summary_stats().")

        S0 = self.paths[0, 0]
        final_prices = self.paths[:, -1]
        returns = (final_prices - S0) / S0

        return {
            "prob_positive": (returns > 0).mean(),
            "expected_return": returns.mean(),
            "var_5": np.percentile(returns, 5),
        }
        

if __name__ == "__main__":
    root = tk.Tk()
    app = GBMForecastDashboard(root)
    root.mainloop()