import asyncio
import os
import sys
import logging
from pathlib import Path

# 添加项目根目录和src到Python路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.append(str(PROJECT_ROOT))
sys.path.append(str(PROJECT_ROOT / "Agent_test" / "src"))

from src.agent import ProductivityAgent

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("./logs/agent.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


async def interactive_mode(agent: ProductivityAgent):
    """交互模式"""
    print("\n" + "=" * 60)
    print(f"🤖 {agent.config.AGENT_NAME} v{agent.config.AGENT_VERSION}")
    print("=" * 60)
    print("输入 '退出', 'quit', 或 'exit' 来结束对话")
    print("输入 '状态' 查看Agent状态")
    print("输入 '总结' 获取今日工作总结")
    print("=" * 60)

    while True:
        try:
            user_input = input("\n👤 你: ").strip()

            if user_input.lower() in ['退出', 'quit', 'exit']:
                print("👋 再见！感谢使用！")
                break
            elif user_input.lower() == '状态':
                status = agent.get_status()
                print(f"\n📊 Agent状态:")
                for key, value in status.items():
                    print(f"   {key}: {value}")
                continue
            elif user_input.lower() == '总结':
                print("\n📈 正在生成今日总结...")
                response = await agent.get_daily_summary()
                print(f"🤖 Agent: {response}")
                continue
            elif user_input.lower() == '帮助':
                print("\n📋 可用命令:")
                print("   '退出' - 结束程序")
                print("   '状态' - 查看Agent状态")
                print("   '总结' - 获取今日工作总结")
                print("   '帮助' - 显示此帮助信息")
                continue

            if user_input:
                print("⏳ 处理中...")
                response = await agent.process_request(user_input)
                print(f"🤖 Agent: {response}")

        except KeyboardInterrupt:
            print("\n\n👋 再见！")
            break
        except Exception as e:
            print(f"❌ 出错: {e}")


async def single_command_mode(agent: ProductivityAgent, command: str):
    """单命令模式"""
    print(f"🚀 执行命令: {command}")
    response = await agent.process_request(command)
    print(f"🤖 Agent: {response}")


async def main():
    """主函数"""
    try:
        # 初始化Agent
        agent = ProductivityAgent()
        await agent.initialize()

        # 检查命令行参数
        if len(sys.argv) > 1:
            # 单命令模式
            command = " ".join(sys.argv[1:])
            await single_command_mode(agent, command)
        else:
            # 交互模式
            await interactive_mode(agent)

    except Exception as e:
        logger.error(f"启动失败: {e}")
        print(f"❌ 启动失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    # 创建必要的目录
    os.makedirs("./logs", exist_ok=True)
    os.makedirs("./data", exist_ok=True)

    # 运行主程序
    asyncio.run(main())