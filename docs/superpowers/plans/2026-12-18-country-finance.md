# 国别金融数据 Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans in this session.

**Goal:** 落实 SC-008 两项 P0 和一项 P1。

**Architecture:** 国别策略、原件归档、统一 API 与集中缺失说明。

**Tech Stack:** DuckDB、FastAPI、Vue。

**Spec:** [国别金融数据](../specs/2026-12-18-country-finance-design.md)

## Global Constraints

BR-018 至 BR-020，仅 v2。

## Review Focus

同源转载、精度、错维度、历史丢失、缺期。

### Task 1: 国别金融来源到画像

- [x] P0：临时库验证人民银行优先、统计局补位、失败保留和国别隔离。两份报告各 10 条；2025 年 M2 为 340.29 万亿元。
- [x] P0：IMF 年度货币 149 条、市场利率 179 条。四个来源联网同步，正式库年度 26 份及 BIS 2 份原件回放一致。
- [x] P1：375 像素浏览器核对中国 10 项、WDI 六项缺口、切换 2024 年与韩国 2.66%、日本 1,638.0079 万亿本币。后端 39 项、前端 18 项、字典检查与生产构建通过。本地自审；主包约 629 kB，未运行远程 CI。
