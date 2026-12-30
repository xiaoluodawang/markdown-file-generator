# {{title}}

| 项目 | 内容 |
| --- | --- |
| 服务 | {{project}} |
| 版本 | v1.0 |
| 作者 | {{author}} |
| 更新 | {{date}} |
| Base URL | `https://api.example.com/v1` |

## 1. 通用约定

### 1.1 请求格式

- 方法：`GET` / `POST` / `PUT` / `DELETE`
- 编码：`Content-Type: application/json; charset=utf-8`
- 时间：ISO 8601，UTC 时区，例如 `2026-12-30T08:00:00Z`
- 分页：`page`（从 1 开始）、`size`（默认 20，最大 100）

### 1.2 鉴权

```http
Authorization: Bearer <access_token>
```

Token 有效期 {{待补充}}，过期返回 `401`，需用 refresh_token 换新。

### 1.3 统一响应

```json
{
  "code": 0,
  "message": "ok",
  "data": {},
  "requestId": "8f2c1d"
}
```

| 字段 | 类型 | 必返 | 说明 |
| --- | --- | --- | --- |
| code | int | 是 | 0 表示成功，非 0 见错误码表 |
| message | string | 是 | 面向开发者的错误描述 |
| data | object | 否 | 业务数据，失败时为 null |
| requestId | string | 是 | 排障用，反馈问题时提供 |

### 1.4 错误码

| code | HTTP | 含义 | 处理建议 |
| --- | --- | --- | --- |
| 0 | 200 | 成功 | - |
| 40001 | 400 | 参数校验失败 | 按 `message` 修正入参 |
| 40100 | 401 | 未认证或 Token 过期 | 重新获取 Token |
| 40300 | 403 | 无权限 | 检查账号权限 |
| 42900 | 429 | 触发限流 | 退避重试，QPS 上限 {{待补充}} |
| 50000 | 500 | 服务内部错误 | 带 requestId 联系值班 |

## 2. 接口列表

### 2.1 创建{{资源}}

`POST /{{资源}}`

**请求参数**

| 参数 | 位置 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| name | body | string | 是 | 名称，1–64 字符 |
| {{待补充}} | body | | | |

**请求示例**

```json
{
  "name": "示例名称"
}
```

**响应示例**

```json
{
  "code": 0,
  "message": "ok",
  "data": { "id": 1001, "name": "示例名称", "createdAt": "2026-12-30T08:00:00Z" },
  "requestId": "8f2c1d"
}
```

**幂等性**：携带 `Idempotency-Key` 头时同一 Key 重复提交返回首次结果，保留 {{待补充}} 小时。

### 2.2 查询{{资源}}详情

`GET /{{资源}}/{id}`

| 参数 | 位置 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| id | path | int64 | 是 | 资源 ID |

响应同 2.1；不存在返回 `40400`。

### 2.3 分页查询{{资源}}列表

`GET /{{资源}}?page=1&size=20&keyword=`

| 参数 | 位置 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- | --- |
| page | query | int | 否 | 页码，默认 1 |
| size | query | int | 否 | 每页条数，默认 20 |
| keyword | query | string | 否 | 模糊匹配名称 |

```json
{
  "code": 0,
  "data": { "total": 135, "page": 1, "size": 20, "items": [ { "id": 1001 } ] }
}
```

### 2.4 更新{{资源}}

`PUT /{{资源}}/{id}`，请求体同 2.1，未传字段保持原值。

### 2.5 删除{{资源}}

`DELETE /{{资源}}/{id}`，成功返回 `{"code":0,"data":null}`；重复删除返回成功（幂等）。

## 3. 限流与配额

| 维度 | 限制 | 超限行为 |
| --- | --- | --- |
| 单 Token QPS | {{待补充}} | 429 + `Retry-After` |

## 4. 变更记录

| 版本 | 日期 | 变更内容 | 兼容性 |
| --- | --- | --- | --- |
| v1.0 | {{date}} | 首版 | - |
