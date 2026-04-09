#!/usr/bin/env node

const { chromium } = require('playwright');

async function takeScreenshot(url, outputPath) {
    console.log(`Taking screenshot of ${url}...`);

    const browser = await chromium.launch({
        headless: true,
        args: ['--no-sandbox', '--disable-setuid-sandbox']
    });

    try {
        const page = await browser.newPage();
        await page.setViewportSize({ width: 1280, height: 720 });

        console.log(`Navigating to ${url}...`);
        await page.goto(url, { waitUntil: 'networkidle' });

        console.log(`Saving screenshot to ${outputPath}...`);
        await page.screenshot({
            path: outputPath,
            fullPage: true,
            type: 'png'
        });

        console.log('Screenshot saved successfully!');
        return outputPath;

    } catch (error) {
        console.error('Error taking screenshot:', error);
        throw error;
    } finally {
        await browser.close();
    }
}

// If called directly from command line
if (require.main === module) {
    const args = process.argv.slice(2);
    if (args.length < 2) {
        console.log('Usage: node screenshot-test.js <url> <output-path>');
        process.exit(1);
    }

    const [url, outputPath] = args;
    takeScreenshot(url, outputPath)
        .then(() => {
            console.log('Done!');
            process.exit(0);
        })
        .catch(error => {
            console.error('Failed:', error);
            process.exit(1);
        });
}

module.exports = { takeScreenshot };