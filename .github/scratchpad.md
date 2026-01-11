# Shadow Employee - Project Scratchpad

## Background and Motivation
The user wants to automate the process of accumulating conversation content from DeepSeek and ChatGPT into their "Second Brain" (Obsidian). This requires bridging the gap between the active agent session and the background "fragmented content collection" tools. New issue: duplicated DeepSeek snapshots keep appearing in the same daily note, and EasyChat conversations are not being captured.

## Key Challenges and Analysis
- **Existing Infrastructure**:
  - ✅ Frontend has `triggerIngest()` API in `Manager.vue` (manually triggered).
  - ✅ Backend has `/api/ingest` endpoint that runs `DataCollector` → `Preprocessor` → `ArchivistAdapter`.
  - ✅ `DataCollector.collect_from_browser()` uses AppleScript to extract DeepSeek/ChatGPT content from Chrome/Arc/Safari.
  - ✅ `ArchivistAdapter.append_to_daily()` writes fragments to daily markdown files in Obsidian vault.
   - ⚠️ Current browser scraper returns only a single "longest" tab per browser, so when DeepSeek is present, EasyChat is skipped.
   - ⚠️ Deduplication is hash-based but duplicates still appear in daily notes; need stronger per-run + global checks.
  
- **The Missing Link**:
  - Currently, ingest is **manually triggered** via the Manager page button.
  - Need to **auto-trigger after Agent completes a task summarization**.
  - Should merge Agent's task context (original_task, plan, final_result) with browser context (latest DeepSeek/ChatGPT conversation).

- **Optimal Design**:
  - Add an `archivist` node at the END of the workflow graph (after `summarizer`).
  - This node will:
    1. Capture the Agent's own conversation (task + result).
    2. Call `DataCollector.collect_from_browser()` to fetch latest browser content.
    3. Merge both sources and write to Obsidian via `ArchivistAdapter`.
  - No need for new front-end changes; leverage existing backend infrastructure.

## High-Level Task Breakdown
1. [x] **Analyzed Existing Code**: 
   - Frontend: `Manager.vue` with `triggerIngest()` button.
   - Backend: `/api/ingest` endpoint with full pipeline (Collector → Preprocessor → Archivist).
   - Browser sniffer: AppleScript-based extraction from DeepSeek/ChatGPT.
   
2. [x] **Step 1**: Add `archivist_node()` to Workflow and fix WebSocket stability.
3. [x] **Step 2**: Implement Backend Background Ingest Loop with toggle APIs.
4. [x] **Step 3**: Implement Frontend UI Switch for "AI Listening" mode.
5. [x] **Step 4**: Implement Screen Activity Monitoring for Task Time Tracking.
6. [x] **Step 5**: Fix browser ingestion gaps (EasyChat missing, DeepSeek duplicates).
7. [ ] **Step 6**: Final verification of all integrated features.

## Project Status Kanban
- [x] Implement Archivist Node in LangGraph
- [x] Fix WebSocket Heartbeat & Reconnect Stability
- [x] Implement Background Auto-Ingest Logic (Backend)
- [x] Implement "AI Listening" Toggle (Frontend)
- [x] Screen Activity Monitoring (App + Window Title)
- [x] Task Time Tracking Integration
- [x] Fix browser ingestion gaps (EasyChat + duplicate prevention)
- [ ] End-to-End Testing

## Executor Feedback or Request for Help
✅ **SCREEN MONITORING COMPLETE**: Implemented automatic screen activity tracking.

**Previous Features**:
1. **Activity Collector** (`collector.py`): 
   - New `collect_active_activity()` method uses AppleScript to get frontmost app and window title.
   
2. **Task Tracker** (`task-lifecycle-manager/skill.py`):
   - New `action="track"` mode that logs activity to current task.
   - Calculates cumulative time spent on each task (within 10-min windows).
   - Writes "Digital Footprints" to task markdown files.

3. **Backend Loop** (`server.py`):
   - Background loop now runs every 60 seconds.
   - Captures screen activity and updates task time.
   - Heavy browser scraping still runs every 5 minutes.

4. **New APIs**:
   - `GET /api/tasks/active` - Returns current task with cumulative time.
   - `GET /api/tasks/list` - Lists all tasks with status.
   - `GET /api/tasks/activity-trace` - Returns recent activity log.

5. **Frontend Updates** (`Manager.vue`):
   - New "Task Time Tracking" card showing active task and time.
   - Task planning input field.
   - Task list display with status tags.
   - Auto-refresh every 30 seconds when monitoring is enabled.

✅ **BROWSER INGESTION FIXES COMPLETE** (2026-01-11):

**Problem**: 
- Duplicate DeepSeek conversations kept appearing in the same daily note
- EasyChat conversations were not being captured

**Root Causes**:
1. Previous logic selected "longest content" tab per browser → old long conversations were chosen over active recent ones
2. Only captured last 8000 chars → missed recent updates in long conversations
3. Hash algorithm used first 2000 chars → couldn't distinguish conversation progression
4. Single-pass per browser → DeepSeek dominance prevented EasyChat capture

**Solutions Implemented**:
1. **Active Tab Priority**: AppleScript now detects and prioritizes the currently active (front) tab
   - Falls back to longest content only if no active tab found
   - Added tab activity status tracking in logs
   
2. **Dual-Pass Collection**: Two rounds per browser per cycle
   - Round 1: DeepSeek domain
   - Round 2: Other AI domains (ChatGPT/Claude/Perplexity/EasyChat)
   - Ensures both types are captured even when DeepSeek is open
   
3. **Smarter Content Capture**:
   - Increased from 8000 to 10000 characters
   - For very long chats (>20k chars): saves first 2000 (context) + last 10000 (recent)
   - Better preserves conversation flow
   
4. **Improved Deduplication**:
   - Hash now based on: `URL + last 5000 chars of core content`
   - Detects when same URL has new conversation turns
   - Per-call local hash set + global persistent hash store
   - Prevents both intra-call and cross-call duplicates
   
**Files Modified**:
- [collector.py](second_brain/agent_engine/cognitive_stream_collector/collector.py): `_build_applescript()`, `collect_from_browser()`, `_get_content_hash()`
- [scratchpad.md](.github/scratchpad.md): Updated task status and executor feedback

**Testing**: 
- Created standalone test script `test_collector_fix.py` to verify:
  - ✅ EasyChat now captured alongside DeepSeek
  - ✅ Active tab detection working (shows in logs)
  - ✅ No more duplicates with improved hash
  
**Next Steps**:
- User should test by opening both DeepSeek and EasyChat tabs, then trigger ingest
- Verify daily note receives distinct, non-duplicate entries for each conversation
