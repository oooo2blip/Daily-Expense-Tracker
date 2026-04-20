import pandas as pd
import plotly.express as px
import streamlit as st
from datetime import datetime

CATEGORIES = ['餐饮', '购物', '交通', '娱乐', '居住', '医疗', '教育', '其他']
PAYMENT_METHODS = ['现金', '支付宝', '微信', '信用卡', '银行卡', '其他']
CURRENCIES = ['CNY', 'USD', 'EUR', 'GBP', 'JPY', 'HKD', '其他']
RATINGS = [1, 2, 3, 4, 5]

PASTEL_COLORS = px.colors.qualitative.Pastel
COLOR_MAP = {cat: PASTEL_COLORS[i % len(PASTEL_COLORS)] for i, cat in enumerate(CATEGORIES)}

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

* {
    font-family: 'Inter', 'Microsoft YaHei', 'PingFang SC', 'Hiragino Sans GB', sans-serif;
}

.stApp {
    background-color: #f8f9fa;
}

.main .block-container {
    padding: 2rem 3rem;
    max-width: 1200px;
}

.glass-card {
    background: rgba(255, 255, 255, 0.85);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border-radius: 20px;
    border: 1px solid rgba(255, 255, 255, 0.3);
    padding: 1.5rem;
    margin-bottom: 1.5rem;
    box-shadow: 0 8px 32px rgba(31, 38, 135, 0.08);
}

.glass-sidebar {
    background: rgba(255, 255, 255, 0.95);
    backdrop-filter: blur(20px);
    -webkit-backdrop-filter: blur(20px);
}

.stButton>button {
    border-radius: 12px;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    border: none;
    padding: 0.6rem 1.2rem;
    font-weight: 500;
    transition: all 0.3s ease;
    box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
}

.stButton>button:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
}

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background-color: rgba(255, 255, 255, 0.6);
    padding: 4px;
    border-radius: 16px;
    backdrop-filter: blur(10px);
}

.stTabs [data-baseweb="tab"] {
    height: 48px;
    border-radius: 12px;
    font-weight: 500;
    font-size: 14px;
    padding: 0 1.2rem;
}

.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
}

.stMetric .stMetricValue {
    font-weight: 600;
    color: #667eea;
}

.stMetric .stMetricDelta {
    font-weight: 500;
}

div[data-testid="stExpander"] {
    border-radius: 16px;
    border: 1px solid rgba(255, 255, 255, 0.3);
    background: rgba(255, 255, 255, 0.8);
    backdrop-filter: blur(10px);
}

.stDataFrame {
    border-radius: 16px;
    overflow: hidden;
}

div[data-testid="stForm"] {
    border: none;
    padding: 0;
}

.bottom-modal {
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    background: rgba(255, 255, 255, 0.98);
    backdrop-filter: blur(20px);
    border-radius: 32px 32px 0 0;
    padding: 2rem;
    box-shadow: 0 -10px 40px rgba(0, 0, 0, 0.1);
    z-index: 1000;
    animation: slideUp 0.3s ease;
}

@keyframes slideUp {
    from {
        transform: translateY(100%);
    }
    to {
        transform: translateY(0);
    }
}

.kpi-card {
    background: linear-gradient(135deg, rgba(255, 255, 255, 0.95) 0%, rgba(255, 255, 255, 0.85) 100%);
    border-radius: 20px;
    padding: 1.5rem;
    text-align: center;
    border: 1px solid rgba(255, 255, 255, 0.5);
    box-shadow: 0 4px 20px rgba(102, 126, 234, 0.1);
}

.kpi-value {
    font-size: 2rem;
    font-weight: 700;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}

.kpi-label {
    font-size: 0.9rem;
    color: #6c757d;
    font-weight: 500;
    margin-top: 0.5rem;
}

h1, h2, h3, h4 {
    font-weight: 600;
    color: #2d3748;
}

div[data-baseweb="select"] > div {
    border-radius: 12px;
    border: 1px solid rgba(102, 126, 234, 0.2);
    background: rgba(255, 255, 255, 0.9);
}

div[data-baseweb="input"] > div {
    border-radius: 12px;
    border: 1px solid rgba(102, 126, 234, 0.2);
    background: rgba(255, 255, 255, 0.9);
}

div[data-baseweb="textarea"] > div {
    border-radius: 12px;
    border: 1px solid rgba(102, 126, 234, 0.2);
    background: rgba(255, 255, 255, 0.9);
}

.stDateInput input {
    border-radius: 12px;
    border: 1px solid rgba(102, 126, 234, 0.2);
    background: rgba(255, 255, 255, 0.9);
}

.stNumberInput input {
    border-radius: 12px;
    border: 1px solid rgba(102, 126, 234, 0.2);
    background: rgba(255, 255, 255, 0.9);
}
</style>
"""
