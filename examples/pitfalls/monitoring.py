"""
监控体系实现 - 解决"陷阱3：缺乏监控和告警"

这个示例展示了如何构建大模型应用的监控体系，包括：
1. 延迟监控
2. Token使用量监控
3. 错误率监控
4. 成本监控
5. 自定义指标

作者: AI工程化实践
公众号: ai-engineering
"""

import time
import functools
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict
import json


@dataclass
class LLMCallMetrics:
    """LLM调用指标"""
    timestamp: float
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: float
    success: bool
    error_type: Optional[str] = None
    cost_usd: float = 0.0


@dataclass
class SystemMetrics:
    """系统整体指标"""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    avg_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    p99_latency_ms: float = 0.0
    error_rate: float = 0.0


class MetricsCollector:
    """指标收集器"""
    
    # 模型价格配置（每1K tokens）
    MODEL_PRICING = {
        "gpt-3.5-turbo": {"input": 0.0015, "output": 0.002},
        "gpt-4": {"input": 0.03, "output": 0.06},
        "gpt-4-turbo": {"input": 0.01, "output": 0.03},
    }
    
    def __init__(self, window_size: int = 1000):
        self.window_size = window_size
        self.metrics_history: List[LLMCallMetrics] = []
        self.alert_handlers: List[Callable] = []
        
    def calculate_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """计算API调用成本"""
        pricing = self.MODEL_PRICING.get(model, {"input": 0.0015, "output": 0.002})
        input_cost = (input_tokens / 1000) * pricing["input"]
        output_cost = (output_tokens / 1000) * pricing["output"]
        return input_cost + output_cost
    
    def record(self, model: str, input_tokens: int, output_tokens: int, 
               latency_ms: float, success: bool, error_type: Optional[str] = None):
        """记录一次LLM调用指标"""
        cost = self.calculate_cost(model, input_tokens, output_tokens)
        
        metric = LLMCallMetrics(
            timestamp=time.time(),
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            success=success,
            error_type=error_type,
            cost_usd=cost
        )
        
        self.metrics_history.append(metric)
        
        # 保持窗口大小
        if len(self.metrics_history) > self.window_size:
            self.metrics_history.pop(0)
        
        # 检查告警
        self._check_alerts(metric)
    
    def get_system_metrics(self, last_n_minutes: int = 60) -> SystemMetrics:
        """获取系统整体指标"""
        cutoff_time = time.time() - (last_n_minutes * 60)
        recent_metrics = [m for m in self.metrics_history if m.timestamp >= cutoff_time]
        
        if not recent_metrics:
            return SystemMetrics()
        
        total = len(recent_metrics)
        successful = sum(1 for m in recent_metrics if m.success)
        failed = total - successful
        
        latencies = [m.latency_ms for m in recent_metrics]
        latencies.sort()
        
        return SystemMetrics(
            total_requests=total,
            successful_requests=successful,
            failed_requests=failed,
            total_tokens=sum(m.input_tokens + m.output_tokens for m in recent_metrics),
            total_cost_usd=sum(m.cost_usd for m in recent_metrics),
            avg_latency_ms=sum(latencies) / len(latencies),
            p95_latency_ms=latencies[int(len(latencies) * 0.95)],
            p99_latency_ms=latencies[int(len(latencies) * 0.99)],
            error_rate=failed / total if total > 0 else 0.0
        )
    
    def get_model_breakdown(self) -> Dict[str, Dict]:
        """按模型统计指标"""
        model_stats = defaultdict(lambda: {
            "requests": 0,
            "tokens": 0,
            "cost": 0.0,
            "avg_latency": 0.0,
            "errors": 0
        })
        
        for metric in self.metrics_history:
            stats = model_stats[metric.model]
            stats["requests"] += 1
            stats["tokens"] += metric.input_tokens + metric.output_tokens
            stats["cost"] += metric.cost_usd
            stats["avg_latency"] += metric.latency_ms
            if not metric.success:
                stats["errors"] += 1
        
        # 计算平均值
        for model, stats in model_stats.items():
            if stats["requests"] > 0:
                stats["avg_latency"] /= stats["requests"]
                stats["error_rate"] = stats["errors"] / stats["requests"]
        
        return dict(model_stats)
    
    def register_alert_handler(self, handler: Callable):
        """注册告警处理器"""
        self.alert_handlers.append(handler)
    
    def _check_alerts(self, metric: LLMCallMetrics):
        """检查是否需要触发告警"""
        alerts = []
        
        # 延迟告警
        if metric.latency_ms > 5000:  # 5秒
            alerts.append(f"🐌 延迟过高: {metric.latency_ms:.0f}ms")
        
        # 错误告警
        if not metric.success:
            alerts.append(f"❌ 调用失败: {metric.error_type}")
        
        # 成本告警（单次调用超过$0.1）
        if metric.cost_usd > 0.1:
            alerts.append(f"💰 成本过高: ${metric.cost_usd:.4f}")
        
        # 触发告警
        for alert in alerts:
            for handler in self.alert_handlers:
                handler(alert, metric)


class AlertManager:
    """告警管理器"""
    
    def __init__(self):
        self.alert_history: List[Dict] = []
        self.alert_rules = {
            "latency_p95": {"threshold": 3000, "window": 300},  # 5分钟
            "error_rate": {"threshold": 0.05, "window": 300},    # 5分钟
            "cost_hourly": {"threshold": 10.0, "window": 3600},  # 1小时
        }
    
    def send_alert(self, message: str, metric: LLMCallMetrics):
        """发送告警"""
        alert = {
            "timestamp": datetime.now().isoformat(),
            "message": message,
            "metric": {
                "model": metric.model,
                "latency_ms": metric.latency_ms,
                "cost_usd": metric.cost_usd,
                "success": metric.success
            }
        }
        self.alert_history.append(alert)
        
        # 这里可以集成企业微信、钉钉、Slack等
        print(f"\n🚨 告警触发: {message}")
        print(f"   时间: {alert['timestamp']}")
        print(f"   模型: {metric.model}")
    
    def check_system_alerts(self, collector: MetricsCollector):
        """检查系统级告警"""
        metrics = collector.get_system_metrics(last_n_minutes=5)
        
        # P95延迟告警
        if metrics.p95_latency_ms > self.alert_rules["latency_p95"]["threshold"]:
            self.send_alert(
                f"系统P95延迟过高: {metrics.p95_latency_ms:.0f}ms",
                LLMCallMetrics(
                    timestamp=time.time(),
                    model="system",
                    input_tokens=0,
                    output_tokens=0,
                    latency_ms=metrics.p95_latency_ms,
                    success=True,
                    cost_usd=0.0
                )
            )
        
        # 错误率告警
        if metrics.error_rate > self.alert_rules["error_rate"]["threshold"]:
            self.send_alert(
                f"系统错误率过高: {metrics.error_rate*100:.1f}%",
                LLMCallMetrics(
                    timestamp=time.time(),
                    model="system",
                    input_tokens=0,
                    output_tokens=0,
                    latency_ms=0.0,
                    success=False,
                    cost_usd=0.0
                )
            )


class LLMMonitor:
    """LLM监控装饰器"""
    
    def __init__(self, collector: MetricsCollector):
        self.collector = collector
    
    def monitor(self, model: str):
        """监控装饰器"""
        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                start_time = time.time()
                input_tokens = kwargs.get('input_tokens', 0)
                
                try:
                    result = func(*args, **kwargs)
                    latency_ms = (time.time() - start_time) * 1000
                    
                    # 从结果中提取token使用量
                    output_tokens = result.get('usage', {}).get('completion_tokens', 0) if isinstance(result, dict) else 0
                    
                    self.collector.record(
                        model=model,
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                        latency_ms=latency_ms,
                        success=True
                    )
                    
                    return result
                    
                except Exception as e:
                    latency_ms = (time.time() - start_time) * 1000
                    self.collector.record(
                        model=model,
                        input_tokens=input_tokens,
                        output_tokens=0,
                        latency_ms=latency_ms,
                        success=False,
                        error_type=type(e).__name__
                    )
                    raise
            
            return wrapper
        return decorator


# 监控Dashboard（简化版）
class MetricsDashboard:
    """指标仪表盘"""
    
    def __init__(self, collector: MetricsCollector):
        self.collector = collector
    
    def generate_report(self) -> str:
        """生成监控报告"""
        metrics = self.collector.get_system_metrics(last_n_minutes=60)
        model_breakdown = self.collector.get_model_breakdown()
        
        report = f"""
╔══════════════════════════════════════════════════════════════╗
║                    AI系统监控报告                            ║
║                    {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}                     ║
╚══════════════════════════════════════════════════════════════╝

📊 整体指标（最近1小时）
─────────────────────────────────────────────────────────────
总请求数:       {metrics.total_requests}
成功请求:       {metrics.successful_requests} ({(metrics.successful_requests/metrics.total_requests*100):.1f}%)
失败请求:       {metrics.failed_requests} ({metrics.error_rate*100:.1f}%)
总Token数:      {metrics.total_tokens:,}
总成本:         ${metrics.total_cost_usd:.4f}

⏱️  延迟指标
─────────────────────────────────────────────────────────────
平均延迟:       {metrics.avg_latency_ms:.0f}ms
P95延迟:        {metrics.p95_latency_ms:.0f}ms
P99延迟:        {metrics.p99_latency_ms:.0f}ms

🤖 模型分布
─────────────────────────────────────────────────────────────
"""
        
        for model, stats in model_breakdown.items():
            report += f"""
{model}:
  请求数: {stats['requests']}
  Token数: {stats['tokens']:,}
  成本: ${stats['cost']:.4f}
  平均延迟: {stats['avg_latency']:.0f}ms
  错误率: {stats.get('error_rate', 0)*100:.1f}%
"""
        
        return report
    
    def print_report(self):
        """打印报告"""
        print(self.generate_report())


# 使用示例
def example_usage():
    """监控使用示例"""
    
    # 初始化
    collector = MetricsCollector()
    alert_manager = AlertManager()
    dashboard = MetricsDashboard(collector)
    
    # 注册告警处理器
    collector.register_alert_handler(alert_manager.send_alert)
    
    # 模拟一些LLM调用
    print("🔄 模拟LLM调用...\n")
    
    # 正常调用
    collector.record("gpt-3.5-turbo", 500, 800, 1200, True)
    time.sleep(0.1)
    
    # 慢调用（会触发告警）
    collector.record("gpt-4", 1000, 1500, 6000, True)
    time.sleep(0.1)
    
    # 失败调用（会触发告警）
    collector.record("gpt-3.5-turbo", 300, 0, 500, False, "RateLimitError")
    time.sleep(0.1)
    
    # 高成本调用（会触发告警）
    collector.record("gpt-4", 5000, 8000, 2000, True)
    time.sleep(0.1)
    
    # 更多正常调用
    for i in range(10):
        collector.record("gpt-3.5-turbo", 400, 600, 800 + i*50, True)
    
    # 生成报告
    print("\n" + "="*60)
    dashboard.print_report()
    
    # 检查系统告警
    print("\n🔍 检查系统级告警...")
    alert_manager.check_system_alerts(collector)


if __name__ == "__main__":
    example_usage()
