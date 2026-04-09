#!/usr/bin/env node

const { spawn } = require('child_process');
const path = require('path');

class MCPServerTest {
    constructor() {
        this.serverProcess = null;
        this.messageId = 1;
    }

    async startServer() {
        console.log('Starting MCP Chrome Screenshot Server...');

        this.serverProcess = spawn('node', [path.join(__dirname, 'mcp-chrome-screenshot-server.js')], {
            stdio: ['pipe', 'pipe', 'pipe']
        });

        this.serverProcess.stderr.on('data', (data) => {
            console.error('Server error:', data.toString());
        });

        this.serverProcess.stdout.on('data', (data) => {
            console.log('Server response:', data.toString().trim());
        });

        // Give the server time to start
        await new Promise(resolve => setTimeout(resolve, 1000));
    }

    sendMessage(message) {
        const request = {
            jsonrpc: "2.0",
            id: this.messageId++,
            ...message
        };

        console.log('Sending request:', JSON.stringify(request, null, 2));
        this.serverProcess.stdin.write(JSON.stringify(request) + '\n');
    }

    async runTests() {
        try {
            await this.startServer();

            console.log('\n--- Test 1: Initialize ---');
            this.sendMessage({
                method: 'initialize',
                params: {
                    protocolVersion: "2024-11-05",
                    capabilities: {}
                }
            });

            await this.sleep(2000);

            console.log('\n--- Test 2: List Tools ---');
            this.sendMessage({
                method: 'tools/list',
                params: {}
            });

            await this.sleep(2000);

            console.log('\n--- Test 3: Take Screenshot ---');
            this.sendMessage({
                method: 'tools/call',
                params: {
                    name: 'take_screenshot',
                    arguments: {
                        url: 'http://localhost:8002/static/index.html',
                        outputPath: '/home/ubuntu/devchat/aws-chatbot/mcp-test-screenshot.png'
                    }
                }
            });

            await this.sleep(10000);

            this.cleanup();

        } catch (error) {
            console.error('Test failed:', error);
            this.cleanup();
        }
    }

    sleep(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    cleanup() {
        if (this.serverProcess) {
            this.serverProcess.kill('SIGTERM');
            console.log('\nServer stopped.');
        }
    }
}

// Run tests if this script is executed directly
if (require.main === module) {
    const tester = new MCPServerTest();
    tester.runTests().catch(console.error);
}

module.exports = MCPServerTest;