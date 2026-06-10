#!/bin/bash

# Configuration
PORT=8001
HOST="0.0.0.0"
DISPLAY_HOST="127.0.0.1"
APP_MODULE="app.main:app"
PID_FILE="app.pid"
LOG_FILE="app.log"

# Colors for terminal output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

show_links() {
    echo -e "\n${BLUE}====================================================${NC}"
    echo -e "${GREEN}🚀 PIIMasker Service is Running!${NC}"
    echo -e "${BLUE}====================================================${NC}"
    echo -e "👉 ${GREEN}Web GUI Dashboard:${NC} http://${DISPLAY_HOST}:${PORT}/dashboard"
    echo -e "👉 ${GREEN}Swagger API Docs :${NC} http://${DISPLAY_HOST}:${PORT}/docs"
    echo -e "👉 ${GREEN}ReDoc API Docs   :${NC} http://${DISPLAY_HOST}:${PORT}/redoc"
    echo -e "👉 ${GREEN}Uvicorn Logs     :${NC} tail -f ${LOG_FILE}"
    echo -e "${BLUE}====================================================${NC}\n"
}

open_browser() {
    # Attempt to open the dashboard automatically in the default browser
    echo -e "${BLUE}🌐 Opening Dashboard in your browser...${NC}"
    python -m webbrowser "http://${DISPLAY_HOST}:${PORT}/dashboard" >/dev/null 2>&1 &
}

start_server() {
    # Check if already running
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p "$PID" > /dev/null; then
            echo -e "${YELLOW}⚠️ PIIMasker is already running (PID: $PID).${NC}"
            show_links
            open_browser
            return 0
        else
            echo -e "${YELLOW}🧹 Removing stale PID file...${NC}"
            rm -f "$PID_FILE"
        fi
    fi

    # Fallback process search
    PID=$(pgrep -f "uvicorn.*$APP_MODULE")
    if [ -n "$PID" ]; then
        echo -e "${YELLOW}⚠️ PIIMasker process already exists (PID: $PID). Creating PID file...${NC}"
        echo "$PID" > "$PID_FILE"
        show_links
        open_browser
        return 0
    fi

    echo -e "${GREEN}⚡ Starting PIIMasker on port ${PORT}...${NC}"
    
    # Run uvicorn in the background, log to app.log
    PYTHONPATH=. uvicorn "$APP_MODULE" --host "$HOST" --port "$PORT" --reload > "$LOG_FILE" 2>&1 &
    
    # Save PID
    PID=$!
    echo "$PID" > "$PID_FILE"
    
    echo -e "${YELLOW}⏳ Waiting for engine initialization (loading spaCy model)...${NC}"
    
    # Wait dynamically for the /health endpoint to be ready (up to 45 seconds)
    for i in {1..45}; do
        if curl -s "http://${DISPLAY_HOST}:${PORT}/health" | grep -q '"engine_ready":true' >/dev/null 2>&1; then
            echo -e "${GREEN}✅ Server started successfully (PID: $PID).${NC}"
            show_links
            open_browser
            return 0
        fi
        
        # If the background process dies, stop waiting
        if ! ps -p "$PID" > /dev/null; then
            echo -e "${RED}❌ Server process died during startup.${NC}"
            tail -n 15 "$LOG_FILE"
            rm -f "$PID_FILE"
            return 1
        fi
        
        sleep 1
    done

    echo -e "${RED}❌ Server did not become ready within 45 seconds. Check logs in ${LOG_FILE}:${NC}"
    tail -n 15 "$LOG_FILE"
    return 1
}

stop_server() {
    if [ ! -f "$PID_FILE" ]; then
        # Fallback: find any uvicorn process running app.main:app
        PID=$(pgrep -f "uvicorn.*$APP_MODULE")
        if [ -z "$PID" ]; then
            echo -e "${YELLOW}⚠️ PIIMasker does not seem to be running.${NC}"
            return 0
        fi
    else
        PID=$(cat "$PID_FILE")
    fi

    echo -e "${YELLOW}🛑 Stopping PIIMasker (PID: $PID)...${NC}"
    kill "$PID"
    
    # Wait for it to shutdown
    for i in {1..5}; do
        if ! ps -p "$PID" > /dev/null; then
            echo -e "${GREEN}✅ Server stopped.${NC}"
            rm -f "$PID_FILE"
            return 0
        fi
        sleep 1
    done

    echo -e "${RED}⚠️ Force-stopping server...${NC}"
    kill -9 "$PID"
    rm -f "$PID_FILE"
}

status_server() {
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p "$PID" > /dev/null; then
            echo -e "${GREEN}🟢 PIIMasker is running (PID: $PID).${NC}"
            show_links
        else
            echo -e "${RED}🔴 PIIMasker is NOT running (stale PID file found).${NC}"
        fi
    else
        # Fallback check
        PID=$(pgrep -f "uvicorn.*$APP_MODULE")
        if [ -n "$PID" ]; then
            echo -e "${YELLOW}🟡 PIIMasker is running (PID: $PID, no PID file).${NC}"
            show_links
        else
            echo -e "${RED}🔴 PIIMasker is NOT running.${NC}"
        fi
    fi
}

run_tests() {
    echo -e "${BLUE}🧪 Running Unit and Integration Tests...${NC}"
    PYTHONPATH=. pytest tests/ -v
}

run_eval() {
    echo -e "${BLUE}📈 Running Engine Accuracy Evaluation...${NC}"
    PYTHONPATH=. python scripts/evaluate_accuracy.py
}

usage() {
    echo "Usage: ./run.sh {start|stop|restart|status|test|evaluate}"
    echo "  start    : Start the PIIMasker server in the background"
    echo "  stop     : Stop the PIIMasker server"
    echo "  restart  : Restart the PIIMasker server"
    echo "  status   : Check if the server is running"
    echo "  test     : Run the Pytest test suite"
    echo "  evaluate : Run the accuracy evaluator and generate ACCURACY_REPORT.md"
}

# Main routing
case "$1" in
    start)
        start_server
        ;;
    stop)
        stop_server
        ;;
    restart)
        stop_server
        start_server
        ;;
    status)
        status_server
        ;;
    test)
        run_tests
        ;;
    evaluate)
        run_eval
        ;;
    *)
        usage
        exit 1
        ;;
esac
