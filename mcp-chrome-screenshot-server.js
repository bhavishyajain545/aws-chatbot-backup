#!/usr/bin/env node

const { chromium } = require('playwright');

class ChromeScreenshotMCPServer {
    constructor() {
        this.name = "chrome-screenshot";
        this.version = "1.0.0";
        this.browser = null;
    }

    async handleRequest(request) {
        try {
            switch (request.method) {
                case 'initialize':
                    return this.handleInitialize(request);

                case 'tools/list':
                    return this.handleToolsList();

                case 'tools/call':
                    return this.handleToolCall(request);

                default:
                    throw new Error(`Unknown method: ${request.method}`);
            }
        } catch (error) {
            return {
                error: {
                    code: -32603,
                    message: error.message
                }
            };
        }
    }

    handleInitialize(request) {
        return {
            result: {
                protocolVersion: "2024-11-05",
                capabilities: {
                    tools: {}
                },
                serverInfo: {
                    name: this.name,
                    version: this.version
                }
            }
        };
    }

    handleToolsList() {
        return {
            result: {
                tools: [
                    {
                        name: "take_screenshot",
                        description: "Take a screenshot of a web page",
                        inputSchema: {
                            type: "object",
                            properties: {
                                url: {
                                    type: "string",
                                    description: "URL of the web page to screenshot"
                                },
                                outputPath: {
                                    type: "string",
                                    description: "Path where the screenshot should be saved (optional)"
                                },
                                width: {
                                    type: "number",
                                    description: "Viewport width (default: 1280)",
                                    default: 1280
                                },
                                height: {
                                    type: "number",
                                    description: "Viewport height (default: 720)",
                                    default: 720
                                },
                                fullPage: {
                                    type: "boolean",
                                    description: "Take full page screenshot (default: true)",
                                    default: true
                                }
                            },
                            required: ["url"]
                        }
                    },
                    {
                        name: "get_page_content",
                        description: "Get the text content of a web page",
                        inputSchema: {
                            type: "object",
                            properties: {
                                url: {
                                    type: "string",
                                    description: "URL of the web page to get content from"
                                }
                            },
                            required: ["url"]
                        }
                    }
                ]
            }
        };
    }

    async handleToolCall(request) {
        const { name, arguments: args } = request.params;

        switch (name) {
            case 'take_screenshot':
                return await this.takeScreenshot(args);

            case 'get_page_content':
                return await this.getPageContent(args);

            default:
                throw new Error(`Unknown tool: ${name}`);
        }
    }

    async takeScreenshot(args) {
        const {
            url,
            outputPath = `/tmp/screenshot_${Date.now()}.png`,
            width = 1280,
            height = 720,
            fullPage = true
        } = args;

        if (!this.browser) {
            this.browser = await chromium.launch({
                headless: true,
                args: ['--no-sandbox', '--disable-setuid-sandbox']
            });
        }

        try {
            const page = await this.browser.newPage();
            await page.setViewportSize({ width, height });

            await page.goto(url, { waitUntil: 'networkidle' });

            await page.screenshot({
                path: outputPath,
                fullPage,
                type: 'png'
            });

            await page.close();

            return {
                result: {
                    content: [
                        {
                            type: "text",
                            text: `Screenshot saved to: ${outputPath}`
                        }
                    ]
                }
            };

        } catch (error) {
            throw new Error(`Screenshot failed: ${error.message}`);
        }
    }

    async getPageContent(args) {
        const { url } = args;

        if (!this.browser) {
            this.browser = await chromium.launch({
                headless: true,
                args: ['--no-sandbox', '--disable-setuid-sandbox']
            });
        }

        try {
            const page = await this.browser.newPage();
            await page.goto(url, { waitUntil: 'networkidle' });

            const content = await page.textContent('body');
            await page.close();

            return {
                result: {
                    content: [
                        {
                            type: "text",
                            text: content || "No content found"
                        }
                    ]
                }
            };

        } catch (error) {
            throw new Error(`Page content extraction failed: ${error.message}`);
        }
    }

    async cleanup() {
        if (this.browser) {
            await this.browser.close();
            this.browser = null;
        }
    }
}

// MCP Server Protocol Handler
class MCPServer {
    constructor() {
        this.chromeServer = new ChromeScreenshotMCPServer();
        this.setupHandlers();
    }

    setupHandlers() {
        process.stdin.on('data', async (data) => {
            try {
                const lines = data.toString().trim().split('\n');

                for (const line of lines) {
                    if (line.trim()) {
                        const request = JSON.parse(line);
                        const response = await this.chromeServer.handleRequest(request);

                        if (request.id) {
                            response.id = request.id;
                        }

                        console.log(JSON.stringify(response));
                    }
                }
            } catch (error) {
                const errorResponse = {
                    error: {
                        code: -32700,
                        message: "Parse error: " + error.message
                    }
                };
                console.log(JSON.stringify(errorResponse));
            }
        });

        process.on('SIGTERM', async () => {
            await this.chromeServer.cleanup();
            process.exit(0);
        });

        process.on('SIGINT', async () => {
            await this.chromeServer.cleanup();
            process.exit(0);
        });
    }
}

// Start the MCP server if this script is run directly
if (require.main === module) {
    new MCPServer();
}

module.exports = { ChromeScreenshotMCPServer, MCPServer };