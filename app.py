import streamlit as st
import pandas as pd
import time
import random
from datetime import datetime
import threading

# --- 页面配置 (必须在所有st命令之前) ---
st.set_page_config(page_title="无人机心跳监测系统", layout="wide")

# --- 用 st.session_state 来存储数据，保证每次刷新页面后数据还在 ---
if 'heartbeat_data' not in st.session_state:
    # 初始化一个空的DataFrame，用来存序号和时间
    st.session_state.heartbeat_data = pd.DataFrame(columns=['序号', '时间'])
if 'last_heartbeat_time' not in st.session_state:
    st.session_state.last_heartbeat_time = datetime.now()
if 'is_connected' not in st.session_state:
    st.session_state.is_connected = True
if 'simulation_running' not in st.session_state:
    st.session_state.simulation_running = True
if 'heartbeat_sequence' not in st.session_state:
    st.session_state.heartbeat_sequence = 0

# --- 心跳模拟和接收的函数 ---
def simulate_and_receive():
    # 模拟无人机发送：生成新的心跳包（序号和时间）
    st.session_state.heartbeat_sequence += 1
    new_heartbeat = {
        '序号': st.session_state.heartbeat_sequence,
        '时间': datetime.now()
    }
    
    # 地面站接收：把新数据添加到DataFrame里
    new_df = pd.DataFrame([new_heartbeat])
    st.session_state.heartbeat_data = pd.concat([st.session_state.heartbeat_data, new_df], ignore_index=True)
    
    # 记录最后一次收到心跳包的时间
    st.session_state.last_heartbeat_time = datetime.now()
    st.session_state.is_connected = True
    return new_heartbeat

def monitor_connection():
    # 监测连接状态：如果3秒内没有收到新的心跳包，就判定为掉线
    time_since_last = (datetime.now() - st.session_state.last_heartbeat_time).total_seconds()
    if time_since_last > 3 and st.session_state.is_connected:
        st.session_state.is_connected = False
        # 掉线时，添加一条报警信息到DataFrame里，或者直接在页面顶部报警
        alert_entry = pd.DataFrame([{'序号': 'ALERT', '时间': datetime.now()}])
        st.session_state.heartbeat_data = pd.concat([st.session_state.heartbeat_data, alert_entry], ignore_index=True)

# --- UI布局：两列布局，一列显示图表，一列显示状态 ---
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("📈 心跳序号实时变化趋势")
    # 创建一个空的折线图占位符，稍后动态更新
    chart_placeholder = st.empty()

with col2:
    st.subheader("🛸 无人机连接状态")
    status_placeholder = st.empty()  # 状态显示的占位符
    st.subheader("📋 最新心跳记录")
    log_placeholder = st.empty()     # 最新日志的占位符

# 用于控制模拟频率的变量
SIMULATION_INTERVAL = 1.0  # 每秒发送一次心跳

# --- 主循环：不断模拟心跳包、监测连接状态、更新图表和日志 ---
while st.session_state.simulation_running:
    # 1. 模拟无人机发送心跳
    new_heartbeat = simulate_and_receive()
    
    # 2. 检查连接是否掉线
    monitor_connection()
    
    # 3. 更新折线图：只显示最后100个点，保证性能
    if not st.session_state.heartbeat_data.empty:
        # 过滤掉报警信息，只绘制序号有效的数据
        plot_data = st.session_state.heartbeat_data[st.session_state.heartbeat_data['序号'] != 'ALERT'].copy()
        if not plot_data.empty:
            # 确保序号列是数值类型
            plot_data['序号'] = pd.to_numeric(plot_data['序号'])
            chart_placeholder.line_chart(plot_data.set_index('时间')['序号'])
    
    # 4. 更新状态显示
    if st.session_state.is_connected:
        status_placeholder.success("✅ 在线：心跳包接收正常")
    else:
        status_placeholder.error("🚨 掉线警告：超过3秒未收到心跳包！")
    
    # 5. 更新最新日志显示
    log_placeholder.info(f"最新心跳 | 序号: {new_heartbeat['序号']} | 时间: {new_heartbeat['时间'].strftime('%H:%M:%S')}")
    
    # 6. 按指定频率循环
    time.sleep(SIMULATION_INTERVAL)

# 如果循环结束，显示一条消息（但在这个设计里，模拟会一直运行）
st.write("模拟已停止")