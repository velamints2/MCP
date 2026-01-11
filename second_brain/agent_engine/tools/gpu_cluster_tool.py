# second_brain/agent_engine/tools/gpu_cluster_tool.py
import paramiko
import logging
from typing import Optional
from pydantic import BaseModel, Field
from ..base_tool import BaseTool

logger = logging.getLogger(__name__)

class GPUClusterInput(BaseModel):
    command: str = Field(..., description="要在 GPU 集群上执行的 shell 命令")
    working_dir: Optional[str] = Field(None, description="命令执行的目标工作目录")

class GPUClusterTool(BaseTool):
    """
    影子员工扩展：GPU 集群科研助手。
    允许 Agent 通过 SSH 连接到学校内网 GPU 集群，执行任务提交、状态查询和密码管理。
    """
    name = "gpu_cluster_helper"
    description = "连接并操作内网 GPU 集群，支持执行命令、查询显存、管理密码等。"
    input_schema = GPUClusterInput

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # 固定配置或从环境变量读取
        self.host = "172.18.34.29"
        self.port = 10022
        self.username = "cse12111202"
        self.password = "JKwBeThVz(8p6q*10a"

    def run(self, command: str, working_dir: Optional[str] = None) -> str:
        """执行远程 SSH 命令"""
        # 快捷指令处理 (Claude Skills 风格)
        if command == "check_gpu":
            command = "nvidia-smi"
        elif command == "list_jobs":
            command = "squeue" # 假设使用 Slurm
        elif command == "disk_usage":
            command = "df -h"

        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        try:
            logger.info(f"正在连接到 GPU 集群 {self.host}...")
            client.connect(
                hostname=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                timeout=10
            )
            
            if working_dir:
                command = f"cd {working_dir} && {command}"
            
            logger.info(f"执行远程命令: {command}")
            stdin, stdout, stderr = client.exec_command(command)
            
            output = stdout.read().decode('utf-8')
            error = stderr.read().decode('utf-8')
            
            if error and not output:
                return f"执行出错: {error}"
            
            return output if output else "命令执行成功，无输出。"
            
        except Exception as e:
            logger.error(f"SSH 连接失败: {str(e)}")
            return f"无法连接到集群或执行失败: {str(e)}"
        finally:
            client.close()

    def change_password(self, new_password: str) -> str:
        """封装 yppasswd 的逻辑（示例）"""
        # 注意：密码修改通常需要交互，这里建议由用户在控制台手动执行 yppasswd
        return "请在控制台中输入: ssh cse12111202@172.18.34.29 -p 10022 然后运行 yppasswd 修改密码。"
