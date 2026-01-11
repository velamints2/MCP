import os
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from .schemas import CognitiveFragment

# 导入新增强模块
try:
    from ..thought_connector import ThoughtConnector, SemanticSearchEngine
except ImportError:
    ThoughtConnector = None
    SemanticSearchEngine = None

logger = logging.getLogger(__name__)

class ArchivistAdapter:
    """
    入库层：将碎片写入每日笔记。
    增强功能：集成思想连接者，建立异质连接
    """
    def __init__(self, vault_path: str, enable_connector: bool = True):
        self.vault = Path(vault_path)
        self.enable_connector = enable_connector
        
        # 初始化思想连接者（如果可用）
        if ThoughtConnector and enable_connector:
            try:
                self.connector = ThoughtConnector(vault_path=str(vault_path))
                self.search_engine = SemanticSearchEngine(vault_path=str(vault_path))
                logger.info("✅ 思想连接者已启用")
            except Exception as e:
                logger.warning(f"思想连接者初始化失败: {e}")
                self.connector = None
                self.search_engine = None
        else:
            self.connector = None
            self.search_engine = None

    def append_to_daily(self, fragments: List[CognitiveFragment]):
        if not fragments:
            return
            
        date_str = datetime.now().strftime("%Y-%m-%d")
        daily_dir = self.vault / "daily"
        daily_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = daily_dir / f"{date_str}.md"
        
        # 核心更新：按时间严格排序，不再按来源分组，以保持心流一致性
        sorted_frags = sorted(fragments, key=lambda x: x.datetime)
            
        mode = "a" if file_path.exists() else "w"
        with open(file_path, mode, encoding="utf-8") as f:
            if mode == "w":
                f.write(f"# Daily Log - {date_str}\n\n")
            
            f.write(f"\n--- \n> 📥 认知流采集于 {datetime.now().strftime('%H:%M:%S')}\n")
            
            for item in sorted_frags:
                f.write(f"\n## 🧩 {item.source.upper()} | {item.datetime.strftime('%H:%M:%S')}\n")
                f.write(f"### {item.topic}\n")
                
                # 特殊处理 Web AI 活动，不使用折叠，且美化正文
                if item.source == "browser" or "Activity" in item.topic:
                    f.write(f"{item.content}\n")
                else:
                    f.write(f"- **摘要**: {item.summary}\n")
                    if len(item.content) > 300: # 提高折叠阈值
                         f.write("<details>\n<summary>查看细节原文</summary>\n\n")
                         f.write(f"{item.content}\n\n")
                         f.write("</details>\n")
                    else:
                         f.write(f"- **原文**: {item.content}\n")
                f.write("\n")
        
        logger.info(f"✅ 已将 {len(fragments)} 条碎片写入 {file_path}")
        
        # 新增：写入后尝试建立思想连接
        if self.connector and self.search_engine:
            try:
                self._build_connections_for_note(str(file_path))
            except Exception as e:
                logger.warning(f"建立思想连接失败: {e}")
    
    def _build_connections_for_note(self, note_path: str):
        """为新写入的笔记建立思想连接"""
        try:
            # 查找相关笔记
            related_notes = self.search_engine.find_related_notes(note_path, top_k=5)
            
            if not related_notes:
                logger.debug("未找到相关笔记，跳过连接建立")
                return
            
            # 生成连接分析
            connections = self.connector.build_connections(note_path, related_notes)
            
            # 追加到笔记末尾
            self.connector.append_to_note(note_path, connections)
            logger.info(f"✅ 已为 {os.path.basename(note_path)} 建立思想连接")
        except Exception as e:
            logger.error(f"连接建立过程出错: {e}")
