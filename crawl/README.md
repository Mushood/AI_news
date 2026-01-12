# 📰 Crawl Module

A sophisticated web crawling and scraping system built with Django, designed to extract structured content from news websites with support for multiple crawling strategies and pagination handling.

## 🎯 Overview

The Crawl module provides a robust foundation for web scraping operations, supporting multiple news sources with flexible crawling methods including Playwright and Chrome-based automation. It handles complex pagination patterns, URL extraction, and HTML content management.

## ✨ Key Features

### 🔄 Multi-Method Crawling
- **Playwright-based crawling**: Modern browser automation for JavaScript-heavy sites
- **Chrome/Selenium crawling**: Traditional browser automation support
- **Flexible crawling methods**: Support for different website structures (defimedia, lexpress, lemauricien, 5plus)

### 📋 Pattern-Based URL Extraction
- **Regex pattern matching**: Intelligent URL filtering based on crawling methods
- **Story vs. Website distinction**: Automatic categorization of URLs
- **Exclusion patterns**: Smart filtering to avoid non-content pages

### 🗄️ Data Models

#### `Website`
- Tracks target websites with crawling configuration
- Supports multiple crawling methods per website
- Active/inactive status management

#### `WebsiteList`
- Stores paginated list pages
- Tracks extraction and completion status
- Supports different pagination types

#### `WebsiteSingle`
- Individual article pages
- HTML content storage
- Extraction status tracking

## 🛠️ Management Commands

### List Crawling
```bash
# Playwright-based list crawling
python manage.py 1_1_crawl_list_playwright

# Chrome-based list crawling
python manage.py 1_2_crawl_list_chrome
```

### Single Page Crawling
```bash
# Playwright single page
python manage.py 3_1_crawl_single_playwright

# Chrome single page
python manage.py 3_2_crawl_single_chrome

# Generic single page
python manage.py 3_3_crawl_single
```

### Data Management
```bash
# Extract single pages
python manage.py 2_extract_single

# Remove duplicate URLs
python manage.py 4_remove_duplicate_urls

# Reset website list status
python manage.py 5_reset_website_list
```

## 🏗️ Architecture

### Services

#### `CrawlingPatternService`
Centralized pattern management for different crawling methods:
- **Pattern storage**: Regex patterns for stories, websites, and exclusions
- **Method-based routing**: Automatic pattern selection based on crawling method
- **Extensible design**: Easy addition of new crawling methods

### Supported Crawling Methods

1. **defimedia**: Defi Media news website
2. **lexpress**: L'Express Mauritius
3. **lemauricien**: Le Mauricien
4. **plus**: 5plus.mu

## 💡 Technical Highlights

- **Django ORM**: Efficient database operations with foreign key relationships
- **Status tracking**: Comprehensive state management (running, completed, extracted)
- **Error handling**: Robust error tracking and recovery mechanisms
- **Scalable design**: Supports high-volume crawling operations
- **Flexible pagination**: Handles various pagination strategies

## 🔗 Integration

This module serves as the foundation for the news processing pipeline:
- Provides raw HTML content to the `news` module
- Supports multiple extraction strategies
- Enables parallel processing of multiple websites

## 📊 Data Flow

```
Website → WebsiteList (pagination) → WebsiteSingle (articles) → News Module
```

## 🎓 Skills Demonstrated

- **Web Scraping**: Advanced scraping techniques with multiple tools
- **Browser Automation**: Playwright and Selenium integration
- **Pattern Matching**: Regex-based URL filtering and extraction
- **Database Design**: Efficient Django model relationships
- **State Management**: Complex workflow state tracking
- **Error Handling**: Robust error recovery and logging

