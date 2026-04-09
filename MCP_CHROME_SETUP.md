# Chrome MCP Server Setup

This document describes the Chrome MCP (Model Context Protocol) server setup for taking screenshots of web applications, specifically the AWS Chatbot UI.

## Installation Summary

### Prerequisites Met
- ✅ Google Chrome 139.0.7258.127 installed at `/usr/bin/google-chrome`
- ✅ Node.js v20.19.4 and npm v11.5.2 installed via NVM
- ✅ Playwright v1.55.1 installed locally with Chromium browser support

### Installed Components
- ✅ Playwright (for browser automation)
- ✅ Custom MCP Chrome Screenshot Server
- ✅ Test utilities

## Files Created

### 1. Screenshot Test Script
**File**: `/home/ubuntu/devchat/aws-chatbot/screenshot-test.js`
- Simple standalone script for testing screenshot functionality
- Usage: `node screenshot-test.js <url> <output-path>`

### 2. MCP Chrome Screenshot Server
**File**: `/home/ubuntu/devchat/aws-chatbot/mcp-chrome-screenshot-server.js`
- Full MCP-compatible server with JSON-RPC protocol support
- Provides tools: `take_screenshot` and `get_page_content`
- Handles browser lifecycle management

### 3. MCP Server Test Client
**File**: `/home/ubuntu/devchat/aws-chatbot/test-mcp-server.js`
- Test client for validating MCP server functionality
- Demonstrates proper MCP protocol communication

### 4. Configuration Files
**File**: `/home/ubuntu/devchat/aws-chatbot/mcp-server-config.json`
- MCP server configuration for Claude Desktop integration

## Usage

### Direct Screenshot Test
```bash
cd /home/ubuntu/devchat/aws-chatbot
node screenshot-test.js http://localhost:8002/static/index.html screenshot.png
```

### MCP Server Mode
```bash
# Start the MCP server (listens on stdin/stdout)
cd /home/ubuntu/devchat/aws-chatbot
node mcp-chrome-screenshot-server.js

# Test with the test client
node test-mcp-server.js
```

### Available MCP Tools

#### 1. take_screenshot
Takes a screenshot of any web page.

**Parameters:**
- `url` (required): URL to screenshot
- `outputPath` (optional): Where to save the screenshot
- `width` (optional): Viewport width (default: 1280)
- `height` (optional): Viewport height (default: 720)
- `fullPage` (optional): Full page screenshot (default: true)

#### 2. get_page_content
Extracts text content from a web page.

**Parameters:**
- `url` (required): URL to extract content from

## Test Results

✅ **Successfully tested** taking screenshots of `http://localhost:8002/static/index.html`
✅ **Screenshot files created**:
  - `/home/ubuntu/devchat/aws-chatbot/aws-chatbot-screenshot.png` (274KB)
  - `/home/ubuntu/devchat/aws-chatbot/mcp-test-screenshot.png` (274KB)

The screenshots successfully capture the full AWS Chatbot UI including:
- Dashboard metrics (EC2 instances, S3 buckets, costs)
- System health indicators
- AI Assistant chat interface
- Navigation sidebar

## Integration

The MCP server can be integrated with Claude Desktop or other MCP-compatible clients using the configuration in `mcp-server-config.json`.

## Browser Configuration

The server uses Playwright's Chromium with the following optimizations:
- Headless mode for server environments
- No sandbox mode for container compatibility
- Network idle detection for complete page loads
- Full page screenshot capability

## Dependencies

```json
{
  "playwright": "^1.55.1"
}
```

All required browser binaries are automatically managed by Playwright.