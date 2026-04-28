/**
 * SMS Cat Web - API 封装层
 * 统一管理所有与后端 FastAPI 服务的 HTTP 请求
 */

const API_BASE = 'http://localhost:8000';  // FastAPI 后端服务地址

const Api = {
  /**
   * 通用请求方法
   */
  async request(method, path, body = null) {
    const url = `${API_BASE}${path}`;
    const options = {
      method,
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
    };
    if (body) {
      options.body = JSON.stringify(body);
    }
    try {
      console.log(`[API] ${method} ${url}`);
      const resp = await fetch(url, options);
      console.log(`[API] ${method} ${path} → HTTP ${resp.status}`);
      
      // 先检查HTTP状态
      if (!resp.ok) {
        let errText = '';
        try { errText = await resp.text(); } catch(e) {}
        // 检查是否返回了HTML（说明打到了错误的服务器）
        if (errText.trim().startsWith('<!DOCTYPE') || errText.trim().startsWith('<html')) {
          throw new Error(`服务器返回了HTML而非JSON，请检查后端是否在 ${API_BASE} 运行。可能原因: API地址配置错误或后端未启动`);
        }
        throw new Error(`HTTP ${resp.status}: ${errText.slice(0, 200)}`);
      }
      
      const data = await resp.json();
      return data;
    } catch (err) {
      console.error(`[API] ${method} ${path} 失败:`, err);
      throw err;
    }
  },

  /** 获取模组状态 */
  async getStatus() {
    return this.request('GET', '/api/status');
  },

  /** 获取短信列表 */
  async getSmsList() {
    return this.request('GET', '/api/sms/list');
  },

  /** Dashboard合并接口（一次请求获取状态+消息列表，性能优化） */
  async getDashboard() {
    return this.request('GET', '/api/dashboard');
  },

  /** 发送单条短信 { Mobile, Content } */
  async sendSms(mobile, content) {
    return this.request('POST', '/api/sms/send', { Mobile: mobile, Content: content });
  },

  /** 批量发送 [{ Mobile, Content }, ...] */
  async batchSend(messages) {
    return this.request('POST', '/api/sms/batch', { messages });
  },

  /** 读取单条短信详情 */
  async readSms(index) {
    return this.request('GET', `/api/sms/read/${index}`);
  },

  /** 删除单条短信 */
  async deleteSms(index) {
    return this.request('DELETE', `/api/sms/delete/${index}`);
  },

  /** 清空所有已读短信 */
  async deleteAllSms() {
    return this.request('DELETE', '/api/sms/delete/all');
  },
};

// 导出到全局
window.Api = Api;
