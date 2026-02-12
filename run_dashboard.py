import os
import webbrowser
import threading
import time
import sys

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from flask_app import app

def open_browser():
    """Open the dashboard in the default browser"""
    print("Opening dashboard in browser...")
    time.sleep(2)
    webbrowser.open('http://localhost:8080')

if __name__ == '__main__':
    print("Starting US Market Dashboard...")
    
    # Start browser in a separate thread
    threading.Thread(target=open_browser).start()
    
    # Run Flask app
    # Disable debug reloader to prevent double browser open
    app.run(port=8080, debug=False)
