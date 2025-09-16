#!/usr/bin/env python3
"""
Enhanced web server to serve the frontend HTML file with data management
"""

import http.server
import socketserver
import webbrowser
import os
import sys
from pathlib import Path

class EnhancedHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/' or self.path == '/frontend.html':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            with open('enhanced_frontend.html', 'rb') as f:
                self.wfile.write(f.read())
        elif self.path == '/original':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            with open('frontend.html', 'rb') as f:
                self.wfile.write(f.read())
        else:
            super().do_GET()

def serve_enhanced_frontend(port=3000):
    """Serve the enhanced frontend HTML file"""
    
    # Change to the directory containing the HTML file
    frontend_dir = Path(__file__).parent
    os.chdir(frontend_dir)
    
    # Check if enhanced_frontend.html exists
    if not os.path.exists('enhanced_frontend.html'):
        print("Error: enhanced_frontend.html not found!")
        return
    
    # Create a simple HTTP server
    handler = EnhancedHTTPRequestHandler
    
    try:
        with socketserver.TCPServer(("", port), handler) as httpd:
            print(f"Enhanced Frontend server running at http://localhost:{port}")
            print(f"Serving enhanced_frontend.html from {frontend_dir}")
            print("Press Ctrl+C to stop the server")
            print(f"Original frontend available at: http://localhost:{port}/original")
            
            # Open browser automatically
            webbrowser.open(f'http://localhost:{port}/')
            
            # Start serving
            httpd.serve_forever()
            
    except KeyboardInterrupt:
        print("\nServer stopped by user")
    except OSError as e:
        if e.errno == 48:  # Address already in use
            print(f"Port {port} is already in use. Trying port {port + 1}")
            serve_enhanced_frontend(port + 1)
        else:
            print(f"Error starting server: {e}")

if __name__ == "__main__":
    port = 3000
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print("Invalid port number. Using default port 3000")
    
    serve_enhanced_frontend(port)
