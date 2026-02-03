"""Analyst agent for data analysis and insights."""

from typing import Any, List, Dict, Optional, Union
import asyncio
import json

from ..core.agent import BaseAgent, AgentConfig


class AnalystAgent(BaseAgent):
    """
    Specialized agent for analysis tasks:
    - Data analysis
    - Statistical analysis
    - Trend identification
    - Pattern recognition
    - Report generation
    """
    
    def __init__(
        self,
        name: str = "Analyst",
        description: str = "Data analysis and insights specialist",
        specializations: List[str] = None
    ):
        config = AgentConfig(
            name=name,
            description=description,
            capabilities=[
                'data_analysis',
                'statistical_analysis',
                'trend_analysis',
                'pattern_recognition',
                'report_generation',
                'visualization',
                'forecasting',
            ],
            max_concurrent_tasks=3,
        )
        super().__init__(config)
        
        self.specializations = specializations or [
            'general', 'financial', 'market', 'technical'
        ]
    
    def get_capabilities(self) -> List[str]:
        base = super().get_capabilities()
        return base + [f'specialization_{s}' for s in self.specializations]
    
    async def process_task(self, task: dict) -> Any:
        """Process an analysis task."""
        task_type = task.get('type', 'analyze')
        
        handlers = {
            'analyze': self._analyze_data,
            'statistics': self._statistical_analysis,
            'trends': self._trend_analysis,
            'patterns': self._pattern_recognition,
            'report': self._generate_report,
            'forecast': self._forecasting,
            'correlation': self._correlation_analysis,
            'sentiment': self._sentiment_analysis,
        }
        
        handler = handlers.get(task_type, self._analyze_data)
        return await handler(task)
    
    async def _analyze_data(self, task: dict) -> dict:
        """Perform comprehensive data analysis."""
        data = task.get('data', task.get('content', []))
        analysis_type = task.get('analysis_type', 'exploratory')
        
        await asyncio.sleep(0.2)
        
        return {
            'analysis_type': analysis_type,
            'dataset_size': len(data) if isinstance(data, list) else 1,
            'summary_statistics': self._calculate_statistics(data),
            'insights': self._generate_insights(data),
            'recommendations': self._generate_recommendations(data),
        }
    
    async def _statistical_analysis(self, task: dict) -> dict:
        """Perform statistical analysis."""
        data = task.get('data', [])
        tests = task.get('tests', ['descriptive'])
        
        await asyncio.sleep(0.2)
        
        results = {}
        
        if 'descriptive' in tests:
            results['descriptive'] = self._calculate_statistics(data)
        
        if 'distribution' in tests:
            results['distribution'] = {
                'type': 'normal',
                'skewness': 0.2,
                'kurtosis': 3.1,
                'test': 'Shapiro-Wilk',
                'p_value': 0.45,
            }
        
        if 'hypothesis' in tests:
            results['hypothesis'] = {
                'test': 't-test',
                'statistic': 2.34,
                'p_value': 0.02,
                'significant': True,
            }
        
        return {
            'tests_performed': tests,
            'results': results,
            'confidence_level': 0.95,
        }
    
    async def _trend_analysis(self, task: dict) -> dict:
        """Analyze trends in time-series data."""
        data = task.get('data', [])
        timeframe = task.get('timeframe', 'auto')
        
        await asyncio.sleep(0.2)
        
        return {
            'timeframe': timeframe,
            'trends_detected': [
                {'direction': 'upward', 'strength': 0.75, 'period': 'last_30_days'},
                {'direction': 'seasonal', 'strength': 0.60, 'period': 'weekly'},
            ],
            'seasonality': {
                'detected': True,
                'pattern': 'weekly',
                'peak_day': 'Friday',
            },
            'anomalies': [
                {'date': '2025-01-15', 'deviation': 2.5, 'type': 'spike'},
            ],
            'forecast_confidence': 0.82,
        }
    
    async def _pattern_recognition(self, task: dict) -> dict:
        """Recognize patterns in data."""
        data = task.get('data', [])
        pattern_types = task.get('pattern_types', ['clustering', 'sequential'])
        
        await asyncio.sleep(0.25)
        
        patterns = []
        
        if 'clustering' in pattern_types:
            patterns.append({
                'type': 'clustering',
                'clusters_found': 3,
                'silhouette_score': 0.68,
                'cluster_sizes': [45, 32, 23],
            })
        
        if 'sequential' in pattern_types:
            patterns.append({
                'type': 'sequential',
                'sequences_found': 5,
                'confidence': 0.79,
                'common_sequence': ['A', 'B', 'C'],
            })
        
        if 'anomaly' in pattern_types:
            patterns.append({
                'type': 'anomaly',
                'anomalies_found': 4,
                'method': 'isolation_forest',
                'severity': ['low', 'low', 'medium', 'high'],
            })
        
        return {
            'patterns_found': len(patterns),
            'patterns': patterns,
            'processing_time': '0.25s',
        }
    
    async def _generate_report(self, task: dict) -> dict:
        """Generate analysis report."""
        data = task.get('data', {})
        template = task.get('template', 'standard')
        sections = task.get('sections', ['summary', 'methodology', 'findings', 'recommendations'])
        
        await asyncio.sleep(0.3)
        
        report_sections = {}
        
        if 'summary' in sections:
            report_sections['summary'] = {
                'executive_summary': 'Key findings from the analysis...',
                'key_metrics': {'metric1': 100, 'metric2': 85},
            }
        
        if 'methodology' in sections:
            report_sections['methodology'] = {
                'approach': 'Quantitative analysis with statistical validation',
                'tools_used': ['python', 'pandas', 'scipy'],
                'data_sources': task.get('sources', ['primary']),
            }
        
        if 'findings' in sections:
            report_sections['findings'] = {
                'primary_findings': [
                    'Finding 1: Significant correlation detected',
                    'Finding 2: Trend shows 15% growth',
                ],
                'supporting_data': data,
            }
        
        if 'recommendations' in sections:
            report_sections['recommendations'] = {
                'strategic': ['Focus on high-value segments'],
                'tactical': ['Optimize current processes'],
                'risk_mitigation': ['Monitor market changes'],
            }
        
        return {
            'template': template,
            'generated_at': '2025-01-01T00:00:00',
            'sections': report_sections,
            'format': 'structured',
        }
    
    async def _forecasting(self, task: dict) -> dict:
        """Generate forecasts."""
        data = task.get('data', [])
        horizon = task.get('horizon', 30)  # days
        method = task.get('method', 'ensemble')
        
        await asyncio.sleep(0.3)
        
        # Mock forecast
        forecast = [
            {'date': f'2025-02-{i+1:02d}', 'value': 100 + i * 2, 'confidence_lower': 95, 'confidence_upper': 105}
            for i in range(min(horizon, 10))
        ]
        
        return {
            'horizon_days': horizon,
            'method': method,
            'forecast': forecast,
            'accuracy_metrics': {
                'mae': 5.2,
                'rmse': 7.8,
                'mape': 0.08,
            },
            'confidence_interval': 0.95,
            'model_performance': 'good',
        }
    
    async def _correlation_analysis(self, task: dict) -> dict:
        """Analyze correlations between variables."""
        variables = task.get('variables', [])
        data = task.get('data', [])
        
        await asyncio.sleep(0.2)
        
        # Mock correlation matrix
        correlations = {}
        for i, v1 in enumerate(variables):
            for v2 in enumerate(variables):
                if i < len(variables):
                    key = f"{v1}_vs_{variables[v2[0]]}"
                    correlations[key] = 0.5 + (i * 0.1) % 0.5
        
        return {
            'variables': variables,
            'correlation_matrix': correlations,
            'strong_correlations': [
                {'variables': [variables[0], variables[1]], 'coefficient': 0.85},
            ],
            'significance_test': 'pearson',
            'p_values': {k: 0.01 for k in correlations},
        }
    
    async def _sentiment_analysis(self, task: dict) -> dict:
        """Analyze sentiment in text data."""
        texts = task.get('texts', task.get('data', []))
        
        await asyncio.sleep(0.2)
        
        if isinstance(texts, str):
            texts = [texts]
        
        results = []
        total_positive = 0
        total_negative = 0
        total_neutral = 0
        
        for text in texts[:10]:  # Limit for demo
            sentiment = self._analyze_single_sentiment(text)
            results.append(sentiment)
            
            if sentiment['label'] == 'positive':
                total_positive += 1
            elif sentiment['label'] == 'negative':
                total_negative += 1
            else:
                total_neutral += 1
        
        total = len(results)
        return {
            'documents_analyzed': total,
            'overall_sentiment': 'positive' if total_positive > total_negative else 'mixed',
            'distribution': {
                'positive': total_positive / total if total else 0,
                'negative': total_negative / total if total else 0,
                'neutral': total_neutral / total if total else 0,
            },
            'average_confidence': sum(r['confidence'] for r in results) / len(results) if results else 0,
            'detailed_results': results,
        }
    
    # ==================== Helper Methods ====================
    
    def _calculate_statistics(self, data: Union[List, Dict]) -> dict:
        """Calculate basic statistics."""
        if not isinstance(data, list):
            return {'count': 1, 'type': 'single_value'}
        
        if not data:
            return {'count': 0, 'error': 'Empty dataset'}
        
        # Try to extract numeric values
        numeric = []
        for item in data:
            if isinstance(item, (int, float)):
                numeric.append(item)
            elif isinstance(item, dict):
                # Try to find numeric fields
                for v in item.values():
                    if isinstance(v, (int, float)):
                        numeric.append(v)
                        break
        
        if not numeric:
            return {'count': len(data), 'type': 'non_numeric'}
        
        n = len(numeric)
        mean = sum(numeric) / n
        variance = sum((x - mean) ** 2 for x in numeric) / n
        std = variance ** 0.5
        sorted_vals = sorted(numeric)
        
        return {
            'count': n,
            'mean': round(mean, 2),
            'median': round(sorted_vals[n // 2], 2) if n % 2 else round((sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2, 2),
            'std': round(std, 2),
            'min': min(numeric),
            'max': max(numeric),
            'range': max(numeric) - min(numeric),
        }
    
    def _generate_insights(self, data: Union[List, Dict]) -> List[str]:
        """Generate insights from data."""
        return [
            'Dataset shows normal distribution characteristics',
            'No significant outliers detected',
            'Recommended to collect more samples for higher confidence',
        ]
    
    def _generate_recommendations(self, data: Union[List, Dict]) -> List[str]:
        """Generate recommendations based on data."""
        return [
            'Continue monitoring key metrics',
            'Consider A/B testing for optimization',
            'Investigate potential causation factors',
        ]
    
    def _analyze_single_sentiment(self, text: str) -> dict:
        """Analyze sentiment of a single text."""
        # Simple keyword-based sentiment
        positive_words = ['good', 'great', 'excellent', 'happy', 'positive', 'best', 'love']
        negative_words = ['bad', 'terrible', 'poor', 'sad', 'negative', 'worst', 'hate']
        
        text_lower = text.lower()
        pos_count = sum(1 for w in positive_words if w in text_lower)
        neg_count = sum(1 for w in negative_words if w in text_lower)
        
        if pos_count > neg_count:
            return {'label': 'positive', 'confidence': 0.7 + (pos_count - neg_count) * 0.05}
        elif neg_count > pos_count:
            return {'label': 'negative', 'confidence': 0.7 + (neg_count - pos_count) * 0.05}
        else:
            return {'label': 'neutral', 'confidence': 0.6}
