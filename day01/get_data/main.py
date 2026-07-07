"""
@author: jason
@time: 2024/11/21 2:08
@file: main.py
"""

"""
pip install paho-mqtt -i https://pypi.tuna.tsinghua.edu.cn/simple
"""
import os
import time
from hqyj_mqtt import Mqtt_Clt
import threading
import base64
import numpy as np
import cv2
import queue

RAW_DATA_FOLDER = './dataset/raw'             # 生桃子的保存路径
RIPE_DATA_FOLDER = './dataset/ripe'           # 熟桃子的保存路径
HALF_DATA_FOLDER = './dataset/half_ripe'      # 半生不熟的保存路径

class GetData:
    def __init__(self, ip_broker, port, sub, pub, time_out, folder_path):
        self.mqtt_client = Mqtt_Clt(ip_broker, port, sub, pub, time_out)
        self.folder_path = folder_path
        self.make_dir(self.folder_path)
        
        # 新增停止标记
        self.stop_flag = False
        # 设置守护线程，主线程退出自动销毁子线程
        self.t_recv_data = threading.Thread(target=self.recv_data, daemon=True)
        self.t_recv_data.start()

    def recv_data(self):
        """
        接收数据的线程
        """
        i = 0
        while not self.stop_flag:
            try:
                # get 设置1秒超时，避免永久阻塞，循环检查stop_flag
                image_base64 = self.mqtt_client.mqtt_queue.get(timeout=1)
            except queue.Empty:
                # 队列为空超时，直接下一轮循环，检测停止标记
                continue
            
            # 如果获取的是图像数据
            if 'image' in image_base64:
                # 将Base64编码的字符串解码为原始二进制数据
                image_data = base64.b64decode(image_base64['image'])
                # 将二进制数据转化为一个np.uint8类型的Numpy数组
                image_array = np.frombuffer(image_data, np.uint8)
                # 将Numpy数组解码为OpenCV图像对象
                image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
                save_path = os.path.join(self.folder_path, f'img{i}.jpg')
                cv2.imwrite(save_path, image)
                print(f'图像{i} 已保存至 {save_path}')
                i += 1

    def make_dir(self, folder_path):
        if not os.path.exists(folder_path):
            print(f"{folder_path}不存在!")
            os.makedirs(folder_path)
            print(f"{folder_path}已创建")
        else:
            print(f"{folder_path}已存在, 无需创建")
    
    def stop(self):
        """外部调用停止采集线程"""
        print("\n收到停止信号，正在退出采集线程...")
        self.stop_flag = True
        self.t_recv_data.join(timeout=3)
        print("采集线程已安全退出")

if __name__ == '__main__':
    get_data = GetData('127.0.0.1', 21883, 'bb', 'aa', 60, RIPE_DATA_FOLDER)
    # 控制智能终端平台
    # get_data.mqtt_client.control_device("conveyor", "run")

    try:
        # 主线程循环等待，保持程序运行
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        # Ctrl+C 触发，优雅停止子线程
        get_data.stop()
        print("程序正常退出")
        