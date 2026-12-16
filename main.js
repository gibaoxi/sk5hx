#!/usr/bin/env node
'use strict';

const path = require('path');
const { spawn } = require('child_process');

// 需要同时运行的两个 JS 文件（按实际文件名修改）
const TASKS = [
  { name: 'app1', script: path.join(__dirname, 'index.js') },
  { name: 'app2', script: path.join(__dirname, 'sk5.js') }
];

const children = [];
let shuttingDown = false;

function startTask(task) {
  const child = spawn(process.execPath, [task.script], {
    cwd: __dirname,
    stdio: 'inherit', // 直接把子进程日志输出到当前控制台
    env: process.env
  });

  child.on('exit', (code, signal) => {
    console.log(`[${task.name}] 已退出 (code=${code}, signal=${signal})`);
    // 如果不是主动退出，可以选择 3 秒后自动拉起
    if (!shuttingDown) {
      console.log(`[${task.name}] 3 秒后自动重启...`);
      setTimeout(() => {
        if (!shuttingDown) startTask(task);
      }, 3000);
    }
  });

  child.on('error', (err) => {
    console.error(`[${task.name}] 启动失败:`, err.message);
  });

  children.push(child);
}

// 启动所有任务
for (const task of TASKS) {
  startTask(task);
}

// 主进程收到退出信号时，同步关闭所有子进程
function shutdown(sig) {
  if (shuttingDown) return;
  shuttingDown = true;
  for (const child of children) {
    try {
      child.kill(sig);
    } catch (_) {}
  }
  setTimeout(() => process.exit(0), 500);
}

process.on('SIGINT', () => shutdown('SIGINT'));
process.on('SIGTERM', () => shutdown('SIGTERM'));
