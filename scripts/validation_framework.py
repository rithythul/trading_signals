"""
Comprehensive Validation Framework for A++ Trading System
Walk-forward backtesting, Monte Carlo simulations, and cross-validation
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from scipy import stats
from sklearn.model_selection import TimeSeriesSplit
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
import warnings
warnings.filterwarnings('ignore')


class InstitutionalBacktester:
    """
    Production-grade backtesting with walk-forward optimization
    Prevents lookahead bias and implements proper time series CV
    """
    
    def __init__(self, config: Dict):
        self.config = config
        self.results = {}
        self.statistics = {}
        
    def walk_forward_backtest(self,
                             strategy,
                             data: pd.DataFrame,
                             window_size: int = 252,
                             step_size: int = 21,
                             n_jobs: int = -1) -> Dict:
        """
        Walk-forward analysis with expanding window
        
        Parameters:
        -----------
        strategy: Trading strategy object with fit() and predict() methods
        data: Historical market data
        window_size: Initial training window (days)
        step_size: Rebalancing frequency (days)
        n_jobs: Number of parallel jobs (-1 for all cores)
        """
        
        if n_jobs == -1:
            n_jobs = mp.cpu_count()
        
        results = []
        n_windows = (len(data) - window_size) // step_size
        
        # Parallel processing of windows
        with ProcessPoolExecutor(max_workers=n_jobs) as executor:
            futures = []
            
            for i in range(n_windows):
                train_start = 0
                train_end = window_size + i * step_size
                test_start = train_end
                test_end = min(test_start + step_size, len(data))
                
                # Add gap to prevent lookahead
                gap = 5  # 5-day gap between train and test
                test_start += gap
                
                if test_end > len(data):
                    break
                
                future = executor.submit(
                    self._process_window,
                    strategy,
                    data,
                    train_start,
                    train_end,
                    test_start,
                    test_end
                )
                futures.append(future)
            
            # Collect results
            for future in futures:
                window_result = future.result()
                results.append(window_result)
        
        # Aggregate results
        return self._aggregate_results(results)
    
    def _process_window(self, strategy, data, train_start, train_end, 
                       test_start, test_end) -> Dict:
        """Process single walk-forward window"""
        
        # Split data
        train_data = data.iloc[train_start:train_end]
        test_data = data.iloc[test_start:test_end]
        
        # Train strategy
        strategy.fit(train_data)
        
        # Generate predictions
        predictions = strategy.predict(test_data)
        
        # Calculate returns
        returns = self._calculate_returns(test_data, predictions)
        
        # Calculate metrics
        metrics = {
            'returns': returns,
            'sharpe': self._calculate_sharpe(returns),
            'max_dd': self._calculate_max_drawdown(returns),
            'hit_rate': self._calculate_hit_rate(returns),
            'profit_factor': self._calculate_profit_factor(returns),
        }
        
        return metrics
    
    def purged_cross_validation(self, 
                               strategy,
                               data: pd.DataFrame,
                               n_splits: int = 10,
                               purge_gap: int = 10) -> Dict:
        """
        Purged cross-validation for time series
        Prevents data leakage in financial time series
        """
        
        tscv = TimeSeriesSplit(n_splits=n_splits, gap=purge_gap)
        cv_results = []
        
        for fold, (train_idx, test_idx) in enumerate(tscv.split(data)):
            # Get train/test data
            train_data = data.iloc[train_idx]
            test_data = data.iloc[test_idx]
            
            # Apply embargo (additional safety)
            embargo_size = int(len(test_data) * 0.01)  # 1% embargo
            test_data = test_data.iloc[embargo_size:]
            
            # Train and evaluate
            strategy.fit(train_data)
            predictions = strategy.predict(test_data)
            
            # Calculate metrics
            returns = self._calculate_returns(test_data, predictions)
            
            fold_metrics = {
                'fold': fold,
                'sharpe': self._calculate_sharpe(returns),
                'returns': returns.mean() * 252,  # Annualized
                'volatility': returns.std() * np.sqrt(252),
                'max_drawdown': self._calculate_max_drawdown(returns),
                'calmar': self._calculate_calmar_ratio(returns),
            }
            
            cv_results.append(fold_metrics)
        
        # Statistical significance testing
        cv_df = pd.DataFrame(cv_results)
        
        return {
            'mean_sharpe': cv_df['sharpe'].mean(),
            'std_sharpe': cv_df['sharpe'].std(),
            'sharpe_t_stat': stats.ttest_1samp(cv_df['sharpe'], 0)[0],
            'p_value': stats.ttest_1samp(cv_df['sharpe'], 0)[1],
            'all_folds': cv_results,
        }
    
    def monte_carlo_simulation(self,
                              strategy,
                              data: pd.DataFrame,
                              n_simulations: int = 10000,
                              confidence_levels: List[float] = [0.95, 0.99]) -> Dict:
        """
        Monte Carlo simulation for robustness testing
        """
        
        # Get base returns
        strategy.fit(data)
        base_predictions = strategy.predict(data)
        base_returns = self._calculate_returns(data, base_predictions)
        
        # Historical parameters
        mean_return = base_returns.mean()
        std_return = base_returns.std()
        
        # Run simulations
        simulated_paths = []
        
        for _ in range(n_simulations):
            # Generate random returns with same distribution
            sim_returns = np.random.normal(mean_return, std_return, len(base_returns))
            
            # Add autocorrelation (more realistic)
            ar_coef = 0.1  # Slight momentum
            for i in range(1, len(sim_returns)):
                sim_returns[i] += ar_coef * sim_returns[i-1]
            
            # Add jump risk
            jump_prob = 0.01
            jump_size = np.random.normal(-0.05, 0.02)  # -5% mean, 2% std
            jumps = np.random.binomial(1, jump_prob, len(sim_returns))
            sim_returns += jumps * jump_size
            
            # Calculate cumulative returns
            cum_returns = (1 + pd.Series(sim_returns)).cumprod()
            simulated_paths.append(cum_returns.values)
        
        simulated_paths = np.array(simulated_paths)
        
        # Calculate statistics
        results = {
            'expected_return': np.mean(simulated_paths[:, -1] - 1),
            'expected_volatility': np.std(simulated_paths[:, -1] - 1),
        }
        
        # Calculate VaR and CVaR
        for conf_level in confidence_levels:
            var_level = np.percentile(simulated_paths[:, -1] - 1, 
                                     (1 - conf_level) * 100)
            cvar_level = np.mean(simulated_paths[:, -1][
                simulated_paths[:, -1] - 1 <= var_level] - 1)
            
            results[f'var_{int(conf_level*100)}'] = var_level
            results[f'cvar_{int(conf_level*100)}'] = cvar_level
        
        # Probability of loss
        results['prob_loss'] = np.mean(simulated_paths[:, -1] < 1)
        
        # Maximum drawdown distribution
        max_dds = []
        for path in simulated_paths:
            running_max = np.maximum.accumulate(path)
            drawdown = (path - running_max) / running_max
            max_dds.append(drawdown.min())
        
        results['expected_max_dd'] = np.mean(max_dds)
        results['worst_case_dd'] = np.percentile(max_dds, 1)  # 1st percentile
        
        return results
    
    def calculate_performance_metrics(self, returns: pd.Series) -> Dict:
        """
        Calculate comprehensive performance metrics
        """
        
        # Basic metrics
        total_return = (1 + returns).prod() - 1
        annual_return = (1 + total_return) ** (252 / len(returns)) - 1
        annual_vol = returns.std() * np.sqrt(252)
        
        # Risk-adjusted metrics
        sharpe = self._calculate_sharpe(returns)
        sortino = self._calculate_sortino(returns)
        calmar = self._calculate_calmar_ratio(returns)
        
        # Drawdown metrics
        max_dd = self._calculate_max_drawdown(returns)
        dd_duration = self._calculate_drawdown_duration(returns)
        
        # Higher moments
        skewness = returns.skew()
        kurtosis = returns.kurtosis()
        
        # Tail metrics
        var_95 = returns.quantile(0.05)
        cvar_95 = returns[returns <= var_95].mean()
        
        # Win/loss metrics
        win_rate = (returns > 0).mean()
        avg_win = returns[returns > 0].mean() if len(returns[returns > 0]) > 0 else 0
        avg_loss = returns[returns < 0].mean() if len(returns[returns < 0]) > 0 else 0
        profit_factor = abs(avg_win * win_rate / (avg_loss * (1 - win_rate))) \
                       if avg_loss != 0 else np.inf
        
        return {
            'total_return': total_return,
            'annual_return': annual_return,
            'annual_volatility': annual_vol,
            'sharpe_ratio': sharpe,
            'sortino_ratio': sortino,
            'calmar_ratio': calmar,
            'max_drawdown': max_dd,
            'drawdown_duration': dd_duration,
            'skewness': skewness,
            'kurtosis': kurtosis,
            'var_95': var_95,
            'cvar_95': cvar_95,
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
        }
    
    def _calculate_sharpe(self, returns: pd.Series, risk_free: float = 0.02) -> float:
        """Calculate Sharpe ratio"""
        excess_returns = returns - risk_free / 252
        if excess_returns.std() == 0:
            return 0
        return np.sqrt(252) * excess_returns.mean() / excess_returns.std()
    
    def _calculate_sortino(self, returns: pd.Series, risk_free: float = 0.02) -> float:
        """Calculate Sortino ratio (downside deviation)"""
        excess_returns = returns - risk_free / 252
        downside_returns = excess_returns[excess_returns < 0]
        
        if len(downside_returns) == 0:
            return np.inf
        
        downside_std = np.sqrt(np.mean(downside_returns ** 2))
        if downside_std == 0:
            return np.inf
            
        return np.sqrt(252) * excess_returns.mean() / downside_std
    
    def _calculate_calmar_ratio(self, returns: pd.Series) -> float:
        """Calculate Calmar ratio (return / max drawdown)"""
        annual_return = (1 + returns).prod() ** (252 / len(returns)) - 1
        max_dd = self._calculate_max_drawdown(returns)
        
        if max_dd == 0:
            return np.inf
            
        return annual_return / abs(max_dd)
    
    def _calculate_max_drawdown(self, returns: pd.Series) -> float:
        """Calculate maximum drawdown"""
        cum_returns = (1 + returns).cumprod()
        running_max = cum_returns.expanding().max()
        drawdown = (cum_returns - running_max) / running_max
        return drawdown.min()
    
    def _calculate_drawdown_duration(self, returns: pd.Series) -> int:
        """Calculate maximum drawdown duration in days"""
        cum_returns = (1 + returns).cumprod()
        running_max = cum_returns.expanding().max()
        
        # Find drawdown periods
        in_drawdown = cum_returns < running_max
        
        # Calculate consecutive drawdown days
        max_duration = 0
        current_duration = 0
        
        for is_dd in in_drawdown:
            if is_dd:
                current_duration += 1
                max_duration = max(max_duration, current_duration)
            else:
                current_duration = 0
        
        return max_duration
    
    def _calculate_hit_rate(self, returns: pd.Series) -> float:
        """Calculate win rate"""
        return (returns > 0).mean()
    
    def _calculate_profit_factor(self, returns: pd.Series) -> float:
        """Calculate profit factor (gross profit / gross loss)"""
        gains = returns[returns > 0].sum()
        losses = abs(returns[returns < 0].sum())
        
        if losses == 0:
            return np.inf
            
        return gains / losses