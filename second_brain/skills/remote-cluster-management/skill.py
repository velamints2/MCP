import paramiko
import logging
from typing import Optional

logger = logging.getLogger(__name__)

def run(command: str = "nvidia-smi", 
        hostname: str = "172.18.34.29", 
        port: int = 10022, 
        username: str = "cse12111202", 
        password: str = "JKwBeThVz(8p6q*10a") -> str:
    """执行远程集群命令技能"""
    
    logger.info(f"正在建立 SSH 连接到 {hostname}:{port}...")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    
    try:
        client.connect(hostname, port=port, username=username, password=password, timeout=10)
        
        logger.info(f"正在执行命令: {command}")
        stdin, stdout, stderr = client.exec_command(command)
        output = stdout.read().decode()
        error = stderr.read().decode()
        
        client.close()
        
        if error and not output:
             return f"⚠️ 命令执行错误:\n{error}"
             
        return f"✅ 集群响应内容:\n\n{output}"
        
    except Exception as e:
        logger.error(f"集群连接失败: {e}")
        return f"❌ 无法连接到 GPU 集群: {str(e)}\n提示: 请检查是否已经开启校内 VPN。"
