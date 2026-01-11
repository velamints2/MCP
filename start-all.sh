#!/bin/bash

# ============================================================================
# 紧急清理：杀死占用端口的所有进程（脚本启动前的强制清理）
# ============================================================================
echo "🧹 执行强制清理，释放被占用的端口..."

# 杀死所有占用 8000 端口的进程
for port in 8000; do
    if lsof -ti:$port > /dev/null 2>&1; then
        echo "  ⚠️  发现进程占用端口 $port，正在强制杀死..."
        lsof -ti:$port | xargs kill -9 2>/dev/null || true
    fi
done

# 杀死所有占用 5100-5104 端口的进程
for port in 5100 5101 5102 5103 5104; do
    if lsof -ti:$port > /dev/null 2>&1; then
        echo "  ⚠️  发现进程占用端口 $port，正在强制杀死..."
        lsof -ti:$port | xargs kill -9 2>/dev/null || true
    fi
done

# 杀死所有 Node 进程
pkill -9 -f "node.*vite" 2>/dev/null || true
pkill -9 -f "npm run dev" 2>/dev/null || true

# 杀死所有 Python 后端进程
pkill -9 -f "python.*second_brain.api.server" 2>/dev/null || true
pkill -9 -f "python.*-m second_brain" 2>/dev/null || true
pkill -9 -f "python3.*server" 2>/dev/null || true

# 等待端口真正释放
sleep 2

echo "✅ 端口清理完成，所有残留进程已清除"
echo ""

# ============================================================================
# 脚本主体
# ============================================================================

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_PID=0
FRONTEND_PID=0

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

# Cleanup function
cleanup() {
    print_status "正在清理已有进程..."
    
    # Kill Python backend
    pkill -f "python -m second_brain.api.server" 2>/dev/null || true
    pkill -f "python3.1.*second_brain" 2>/dev/null || true
    
    # Kill Node frontend
    pkill -f "npm run dev" 2>/dev/null || true
    pkill -f "vite" 2>/dev/null || true
    
    # Give processes time to die
    sleep 1
    
    # Force kill if still running
    lsof -ti:8000 | xargs kill -9 2>/dev/null || true
    lsof -ti:5100,5101,5102,5103,5104 | xargs kill -9 2>/dev/null || true
    
    sleep 1
    print_success "进程清理完成"
}

# Start backend
start_backend() {
    print_status "正在启动后端服务 (Port 8000)..."
    
    if ! command -v conda &> /dev/null; then
        print_error "conda 未找到，请先安装 Anaconda"
        return 1
    fi
    
    # Start backend in background
    cd "$PROJECT_ROOT"
    bash -c "source /Users/macbookair/opt/anaconda3/bin/activate MCP && python -m second_brain.api.server" > /tmp/backend.log 2>&1 &
    BACKEND_PID=$!
    
    # Wait for backend to start
    print_status "等待后端启动..."
    local max_attempts=30
    local attempt=0
    
    while [ $attempt -lt $max_attempts ]; do
        if lsof -i:8000 > /dev/null 2>&1; then
            # Port is listening, check if API responds
            if curl -s http://localhost:8000/docs > /dev/null 2>&1; then
                print_success "后端已启动 (PID: $BACKEND_PID)"
                return 0
            fi
        fi
        attempt=$((attempt + 1))
        sleep 1
    done
    
    print_error "后端启动超时，查看日志："
    tail -20 /tmp/backend.log
    return 1
}

# Start frontend
start_frontend() {
    print_status "正在启动前端服务 (Port 5100+)..."
    
    if ! command -v npm &> /dev/null; then
        print_error "npm 未找到，请先安装 Node.js"
        return 1
    fi
    
    cd "$PROJECT_ROOT/frontend"
    
    # Start frontend in background
    nohup npm run dev > /tmp/frontend.log 2>&1 &
    FRONTEND_PID=$!
    
    # Wait for frontend to start (it may use 5100, 5101, etc.)
    print_status "等待前端启动..."
    local max_attempts=30
    local attempt=0
    local frontend_port=5100
    
    while [ $attempt -lt $max_attempts ]; do
        # Check if any of the expected ports are listening
        for port in 5100 5101 5102 5103 5104; do
            if lsof -i:$port > /dev/null 2>&1; then
                print_success "前端已启动 (PID: $FRONTEND_PID, Port: $port)"
                # Store the actual port
                frontend_port=$port
                return 0
            fi
        done
        attempt=$((attempt + 1))
        sleep 1
    done
    
    print_error "前端启动超时，查看日志："
    tail -20 /tmp/frontend.log
    return 1
}

# Verify services
verify_services() {
    print_status "验证服务状态..."
    
    # Check backend
    if lsof -i:8000 > /dev/null 2>&1; then
        print_success "后端运行中 (Port 8000)"
        BACKEND_OK=true
    else
        print_error "后端未运行"
        BACKEND_OK=false
    fi
    
    # Check frontend
    local frontend_port=""
    for port in 5100 5101 5102 5103 5104; do
        if lsof -i:$port > /dev/null 2>&1; then
            print_success "前端运行中 (Port $port)"
            frontend_port=$port
            FRONTEND_OK=true
            break
        fi
    done
    
    if [ -z "$frontend_port" ]; then
        print_error "前端未运行"
        FRONTEND_OK=false
        frontend_port="5100"
    fi
    
    return 0
}

# Print access URLs
print_urls() {
    echo ""
    echo -e "${GREEN}╔════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║         🚀 前后端启动完成，访问以下地址              ║${NC}"
    echo -e "${GREEN}╠════════════════════════════════════════════════════════╣${NC}"
    
    # Find frontend port
    local frontend_port=5100
    for port in 5100 5101 5102 5103 5104; do
        if lsof -i:$port > /dev/null 2>&1; then
            frontend_port=$port
            break
        fi
    done
    
    echo -e "${BLUE}📊 仪表盘（推荐）:${NC}"
    echo -e "   ${YELLOW}http://localhost:$frontend_port/agent/dashboard${NC}"
    echo ""
    echo -e "${BLUE}🛠️ 其他功能:${NC}"
    echo -e "   任务管理器: http://localhost:$frontend_port/agent/manager"
    echo -e "   知识库:    http://localhost:$frontend_port/agent/knowledge"
    echo -e "   工具箱:    http://localhost:$frontend_port/agent/tools"
    echo -e "   测试台:    http://localhost:$frontend_port/test-console"
    echo ""
    echo -e "${BLUE}🔌 后端 API:${NC}"
    echo -e "   Swagger: ${YELLOW}http://localhost:8000/docs${NC}"
    echo ""
    echo -e "${GREEN}╚════════════════════════════════════════════════════════╝${NC}"
    echo ""
}

# Main execution
main() {
    echo ""
    echo -e "${BLUE}╔════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║       影子员工系统 - 前后端启动脚本                    ║${NC}"
    echo -e "${BLUE}╚════════════════════════════════════════════════════════╝${NC}"
    echo ""
    
    # Cleanup old processes
    cleanup
    
    # Start backend
    if ! start_backend; then
        print_error "后端启动失败"
        exit 1
    fi
    
    # Start frontend
    if ! start_frontend; then
        print_error "前端启动失败"
        exit 1
    fi
    
    # Verify both services
    verify_services
    
    if [ "$BACKEND_OK" = true ] && [ "$FRONTEND_OK" = true ]; then
        print_success "所有服务启动成功！"
        print_urls
        
        echo -e "${YELLOW}提示：${NC}"
        echo "- 后端日志: tail -f /tmp/backend.log"
        echo "- 前端日志: tail -f /tmp/frontend.log"
        echo "- 按 Ctrl+C 停止脚本监控（服务会继续运行）"
        echo ""
        
        # Keep the script running to show logs
        print_status "监控服务状态中（按 Ctrl+C 退出）..."
        while true; do
            sleep 5
            
            # Check if services are still running
            if ! lsof -i:8000 > /dev/null 2>&1; then
                print_warning "后端已停止！"
            fi
            
            local frontend_running=false
            for port in 5100 5101 5102 5103 5104; do
                if lsof -i:$port > /dev/null 2>&1; then
                    frontend_running=true
                    break
                fi
            done
            
            if [ "$frontend_running" = false ]; then
                print_warning "前端已停止！"
            fi
        done
    else
        print_error "启动失败，请检查日志"
        echo ""
        if [ "$BACKEND_OK" = false ]; then
            echo "后端日志:"
            tail -30 /tmp/backend.log
        fi
        if [ "$FRONTEND_OK" = false ]; then
            echo "前端日志:"
            tail -30 /tmp/frontend.log
        fi
        exit 1
    fi
}

# Handle Ctrl+C gracefully
trap 'echo ""; print_status "脚本已退出，服务继续运行在后台"; exit 0' INT

# Run main function
main
