#!/bin/bash
# Stops Krishak Sathi (the backend and web app on port 8000).
lsof -ti :8000 | xargs kill 2>/dev/null
echo "Stopped."
