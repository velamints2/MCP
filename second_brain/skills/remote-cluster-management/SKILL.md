# Skill: remote-cluster-management

## Description
管理远程 GPU 集群。支持 SSH 连接、执行命令（如 nvidia-smi）以及监控算力资源状态。

## Input Specification
- `command`: 要在远程集群执行的命令，默认为 "nvidia-smi" (String)
- `hostname`: 集群 IP 或域名 (String)
- `port`: SSH 端口，默认为 22 (Number)
- `username`: 用户名 (String)
- `password`: 密码 (String)

## Rules
1. 始终优先尝试简单的资源查询命令。
2. 在返回结果前，过滤掉不相干的系统登录信息。
3. 如果连接失败，提供清晰的诊断建议（如 VPN 检查）。
