import paramiko
import sys

def test_ssh():
    hostname = "172.18.34.29"
    port = 10022
    username = "cse12111202"
    password = "JKwBeThVz(8p6q*10a"
    
    print(f"尝试连接到集群 {hostname}:{port} (用户: {username})...")
    
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    
    try:
        client.connect(hostname, port=port, username=username, password=password, timeout=10)
        print("✅ SSH 连接成功！")
        
        print("正在查看 GPU 状态 (nvidia-smi)...")
        stdin, stdout, stderr = client.exec_command("nvidia-smi")
        output = stdout.read().decode()
        error = stderr.read().decode()
        
        if output:
            print("GPU 状态:\n", output)
        if error:
            print(" stderr:\n", error)
            
        client.close()
    except Exception as e:
        print(f"❌ 连接失败: {str(e)}")
        print("\n提示: 请确保你已开启校内 VPN。")

if __name__ == "__main__":
    test_ssh()
