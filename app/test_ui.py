"""
Simple test UI for AWS ChatBot
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import httpx
import json

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve test UI"""
    return """
<!DOCTYPE html>
<html>
<head>
    <title>AWS ChatBot - Test UI</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 800px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            padding: 30px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }
        h1 {
            color: #667eea;
            margin-bottom: 30px;
            text-align: center;
        }
        .status {
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
        }
        .status.success { background: #d4edda; color: #155724; }
        .status.error { background: #f8d7da; color: #721c24; }
        .status.info { background: #d1ecf1; color: #0c5460; }
        .test-section {
            margin-bottom: 30px;
            padding: 20px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
        }
        .test-section h2 {
            color: #333;
            margin-bottom: 15px;
        }
        input, textarea {
            width: 100%;
            padding: 10px;
            margin-bottom: 10px;
            border: 1px solid #ddd;
            border-radius: 5px;
            font-size: 14px;
        }
        button {
            background: #667eea;
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 16px;
            margin-right: 10px;
        }
        button:hover {
            background: #5a67d8;
        }
        .response {
            background: #f7f7f7;
            padding: 15px;
            border-radius: 5px;
            margin-top: 15px;
            white-space: pre-wrap;
            font-family: monospace;
            font-size: 12px;
        }
        .chat-box {
            border: 1px solid #ddd;
            border-radius: 10px;
            padding: 20px;
            min-height: 200px;
            max-height: 400px;
            overflow-y: auto;
            margin-bottom: 10px;
            background: #f9f9f9;
        }
        .message {
            margin-bottom: 10px;
            padding: 10px;
            border-radius: 10px;
        }
        .message.user {
            background: #667eea;
            color: white;
            margin-left: 20%;
            text-align: right;
        }
        .message.bot {
            background: #e0e0e0;
            color: #333;
            margin-right: 20%;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🤖 AWS ChatBot Test Interface</h1>

        <div class="status info" id="status">
            <strong>Status:</strong> Checking services...
        </div>

        <!-- Health Check -->
        <div class="test-section">
            <h2>🏥 Health Check</h2>
            <button onclick="checkHealth()">Check System Health</button>
            <div class="response" id="health-response"></div>
        </div>

        <!-- Login Test -->
        <div class="test-section">
            <h2>🔐 Login Test</h2>
            <input type="text" id="username" placeholder="Username (admin)" value="admin">
            <input type="password" id="password" placeholder="Password (admin@123)" value="admin@123">
            <button onclick="login()">Login</button>
            <div class="response" id="login-response"></div>
        </div>

        <!-- Chat Test -->
        <div class="test-section">
            <h2>💬 Chat with AWS</h2>
            <div class="chat-box" id="chat-box"></div>
            <input type="text" id="chat-input" placeholder="Try: list my s3 buckets" onkeypress="if(event.key==='Enter') sendChat()">
            <button onclick="sendChat()">Send</button>
        </div>

        <!-- Quick Commands -->
        <div class="test-section">
            <h2>⚡ Quick Commands</h2>
            <button onclick="quickCommand('list my ec2 instances')">List EC2</button>
            <button onclick="quickCommand('show my s3 buckets')">List S3</button>
            <button onclick="quickCommand('what is my aws cost this month')">Get Costs</button>
            <button onclick="quickCommand('show cloudwatch metrics')">Metrics</button>
        </div>
    </div>

    <script>
        const API_URL = 'http://localhost:8002';
        let accessToken = null;

        // Check health on load
        window.onload = () => {
            checkHealth();
        };

        async function checkHealth() {
            try {
                const response = await fetch(`${API_URL}/health`);
                const data = await response.json();

                document.getElementById('health-response').textContent = JSON.stringify(data, null, 2);

                if (data.status === 'healthy') {
                    updateStatus('All services are healthy! ✅', 'success');
                } else {
                    updateStatus(`Services degraded: ${JSON.stringify(data.services)}`, 'error');
                }
            } catch (error) {
                document.getElementById('health-response').textContent = 'Error: ' + error.message;
                updateStatus('Cannot connect to API! ❌', 'error');
            }
        }

        async function login() {
            const username = document.getElementById('username').value;
            const password = document.getElementById('password').value;

            const formData = new FormData();
            formData.append('username', username);
            formData.append('password', password);

            try {
                const response = await fetch(`${API_URL}/auth/signin`, {
                    method: 'POST',
                    body: formData
                });

                const data = await response.json();

                if (response.ok) {
                    accessToken = data.access_token;
                    document.getElementById('login-response').textContent =
                        `Login successful!\\nUser: ${data.user.username}\\nRole: ${data.user.role}\\nToken: ${accessToken.substring(0, 50)}...`;
                    updateStatus('Logged in successfully! You can now use chat.', 'success');
                } else {
                    document.getElementById('login-response').textContent = `Error: ${data.detail}`;
                    updateStatus('Login failed!', 'error');
                }
            } catch (error) {
                document.getElementById('login-response').textContent = 'Error: ' + error.message;
                updateStatus('Login error!', 'error');
            }
        }

        async function sendChat() {
            if (!accessToken) {
                alert('Please login first!');
                return;
            }

            const input = document.getElementById('chat-input');
            const message = input.value;
            if (!message) return;

            // Add user message to chat
            addMessage(message, 'user');
            input.value = '';

            try {
                const response = await fetch(`${API_URL}/chat`, {
                    method: 'POST',
                    headers: {
                        'Authorization': `Bearer ${accessToken}`,
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({ message })
                });

                const data = await response.json();

                if (response.ok) {
                    addMessage(data.response || 'No response', 'bot');
                    if (data.intent) {
                        addMessage(`Intent: ${JSON.stringify(data.intent)}`, 'bot');
                    }
                } else {
                    addMessage(`Error: ${data.detail}`, 'bot');
                }
            } catch (error) {
                addMessage(`Error: ${error.message}`, 'bot');
            }
        }

        function quickCommand(command) {
            document.getElementById('chat-input').value = command;
            sendChat();
        }

        function addMessage(text, type) {
            const chatBox = document.getElementById('chat-box');
            const message = document.createElement('div');
            message.className = `message ${type}`;
            message.textContent = text;
            chatBox.appendChild(message);
            chatBox.scrollTop = chatBox.scrollHeight;
        }

        function updateStatus(message, type) {
            const status = document.getElementById('status');
            status.className = `status ${type}`;
            status.innerHTML = `<strong>Status:</strong> ${message}`;
        }
    </script>
</body>
</html>
"""

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)