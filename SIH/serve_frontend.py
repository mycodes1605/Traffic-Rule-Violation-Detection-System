#!/usr/bin/env python3
"""
Simple web server to serve the frontend HTML file
"""

import http.server
import socketserver
import webbrowser
import os
import sys
from pathlib import Path

def serve_frontend(port=3000):
    """Serve the frontend HTML file"""
    
    # Change to the directory containing the HTML file
    frontend_dir = Path(__file__).parent
    os.chdir(frontend_dir)
    
    # Check if frontend.html exists
    if not os.path.exists('frontend.html'):
        print("Error: frontend.html not found!")
        return
    
    # Create a simple HTTP server
    handler = http.server.SimpleHTTPRequestHandler
    
    try:
        with socketserver.TCPServer(("", port), handler) as httpd:
            print(f"Frontend server running at http://localhost:{port}")
            print(f"Serving frontend.html from {frontend_dir}")
            print("Press Ctrl+C to stop the server")
            
            # Open browser automatically
            webbrowser.open(f'http://localhost:{port}/frontend.html')
            
            # Start serving
            httpd.serve_forever()
            
    except KeyboardInterrupt:
        print("\nServer stopped by user")
    except OSError as e:
        if e.errno == 48:  # Address already in use
            print(f"Port {port} is already in use. Trying port {port + 1}")
            serve_frontend(port + 1)
        else:
            print(f"Error starting server: {e}")

if __name__ == "__main__":
    port = 3000
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print("Invalid port number. Using default port 3000")
    
    serve_frontend(port)
