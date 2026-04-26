#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
M100M-B2 (Y410E) 短信接收测试
- 配置短信通知模式：新短信自动推送到串口
- 支持读取已存储的短信列表
- 实时监听新短信到达
"""

import serial
import time
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

COM_PORT = 'COM3'
BAUD_RATE = 115200

def cmd(ser, command, wait=1.0):
    """发送AT命令并返回响应"""
    ser.write((command + '\r\n').encode('ascii'))
    time.sleep(wait)
    buf = b''
    deadline = time.time() + wait + 1
    while time.time() < deadline:
        if ser.in_waiting > 0:
            buf += ser.read(ser.in_waiting)
        else:
            time.sleep(0.05)
    text = buf.decode('utf-8', errors='replace').strip()
    print(f'>>> {command}')
    if text:
        for line in text.split('\n'):
            print(f'<<< {line}')
    else:
        print('<<< (no response)')
    print()
    return text

print('=' * 55)
print('  M100M-B2 短信接收功能测试')
print('=' * 55)

ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=5)

try:
    # Step 1: 基础检查
    print('--- [1] AT 测试 ---')
    r = cmd(ser, 'AT')
    
    # Step 2: SIM卡
    print('--- [2] SIM 卡 ---')
    r = cmd(ser, 'AT+CPIN?')
    
    # Step 3: 查看当前短信存储情况
    print('--- [3] 读取已存储短信 (AT+CMGL) ---')
    r = cmd(ser, 'AT+CMGF=1', 0.5)
    r = cmd(ser, 'AT+CSCS="IRA"', 0.5)
    r = cmd(ser, 'AT+CMGL="ALL"', 2)
    
    # Step 4: 配置新短信通知模式（关键！）
    print('--- [4] 配置短信通知模式 (AT+CNMI) ---')
    # CNMI模式说明：
    #   mode=2: 立即推送（不存SIM卡）
    #   mt=1: 接收SMS-DELIVER（普通短信）
    #   bm=2: 缓冲区满时通知
    #   ds=1: SMS已投递时通知
    #   bfr=0: 先清空缓冲区再推送
    r = cmd(ser, 'AT+CNMI=2,1,2,1,0')
    
    if '+CME ERROR' in r or 'ERROR' in r.upper():
        print('  尝试备选方案...')
        r = cmd(ser, 'AT+CNMI=2,2,0,0,0')
    
    # Step 5: 显示当前配置
    print('--- [5] 当前 CNMI 配置 ---')
    r = cmd(ser, 'AT+CNMI?')
    
    print('=' * 55)
    print('  ✅ 短信接收已配置完成！')
    print('  现在请用手机给此 SIM 卡号发一条短信，')
    print('  脚本将自动监听并显示收到的内容。')
    print('=' * 55)
    print()
    
    # Step 6: 实时监听新短信
    print('[监听中] 等待新短信... (Ctrl+C 退出)')
    print('-' * 40)
    
    buffer = b''
    while True:
        if ser.in_waiting > 0:
            chunk = ser.read(ser.in_waiting)
            buffer += chunk
            
            # 检查是否收到完整的一行（以 \r\n 结尾）
            while b'\r\n' in buffer:
                line_bytes, buffer = buffer.split(b'\r\n', 1)
                line = line_bytes.decode('utf-8', errors='replace').strip()
                
                if not line:
                    continue
                
                # 判断是否是新短信通知
                if line.startswith('+CMT:') or '+CMT:' in line:
                    print(f'\n📩 【收到新短信】')
                    print(f'   原始头: {line}')
                    
                    # CMT 格式: +CMT:"号码",,"时间"
                    # 下一行就是内容
                    continue
                    
                elif line and ('+CMT' in str(buffer.decode('utf-8',errors='replace')) or 
                       len(line) > 0 and not line.startswith('AT') and 
                       not line.startswith('+') and not line == 'OK'):
                    # 这可能是短信内容行
                    if any(kw in line for kw in ['+CMT', '+CMGS', '+CGEV', '^MODE', '+NITZ']):
                        continue
                    # 如果上一行有 +CMT，这一行是内容
                    print(f'   📝 内容: {line}')
                    print(f'   ⏰ 时间: {time.strftime("%H:%M:%S")}')
                    print('-' * 40)
                
                elif line and not line.startswith('AT') and line != 'OK':
                    # 其他URC消息
                    print(f'   📡 URC: {line}')
        
        time.sleep(0.1)

except KeyboardInterrupt:
    print('\n\n[停止监听]')

finally:
    ser.close()
    print('串口已关闭。')
