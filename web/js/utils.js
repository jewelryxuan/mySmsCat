/**
 * SMS Cat Web - 工具函数库
 */

const Utils = {
  /** 
   * 计算中文字符串的字节数（UCS-2编码，中文=2字节）
   * 短信限制: 70个汉字(140字节) 或 160个ASCII字符
   */
  smsStats(str) {
    let chinese = 0;
    let ascii = 0;
    for (const ch of str) {
      if (/[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]/.test(ch)) {
        chinese++;
      } else {
        ascii++;
      }
    }
    // 如果包含中文，按UCS-2编码：每个字符2字节，上限140字节=70字
    // 纯英文按GSM编码：上限160字符
    const hasChinese = chinese > 0;
    const totalBytes = hasChinese ? (chinese + ascii) * 2 : ascii;
    const limit = hasChinese ? 70 : 160;
    const bytesLimit = hasChinese ? 140 : 160;
    const segments = Math.ceil(totalBytes / bytesLimit);
    
    return { chinese, ascii, totalChars: chinese + ascii, totalBytes, limit, segments, hasChinese };
  },

  /**
   * 格式化短信时间戳 "26/04/26 15:52:42" -> 可读格式
   */
  formatSmsTime(timeStr) {
    if (!timeStr) return '';
    // 格式: "YY/MM/DD HH:MM:SS"
    const match = timeStr.match(/(\d{2})\/(\d{2})\/(\d{2})\s+(\d{2}):(\d{2}):(\d{2})/);
    if (!match) return timeStr;
    const [, yy, mm, dd, hh, min, ss] = match;
    return `20${yy}-${mm}-${dd} ${hh}:${min}:${ss}`;
  },

  /**
   * 相对时间描述
   */
  timeAgo(dateStr) {
    const now = new Date();
    const date = new Date(dateStr.replace(/-/g, '/'));
    const diff = Math.floor((now - date) / 1000);
    if (diff < 60) return '刚刚';
    if (diff < 3600) return `${Math.floor(diff / 60)}分钟前`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}小时前`;
    if (diff < 604800) return `${Math.floor(diff / 86400)}天前`;
    return dateStr;
  },

  /**
   * 脱敏手机号: 13800138000 -> 138****8000
   */
  maskPhone(phone) {
    const s = phone.replace(/\D/g, '');
    if (s.length <= 7) return phone;
    return s.slice(0, 3) + '****' + s.slice(-4);
  },

  /**
   * 运营商代码 -> 名称
   */
  operatorName(code) {
    const map = {
      '46000': '中国移动', '46002': '中国移动',
      '46001': '中国联通', '46006': '中国联通',
      '46003': '中国电信', '46005': '中国电信', '46011': '中国电信',
      '46007': '中国移动', '46008': '中国联通',
    };
    return map[code] || code || '未知';
  },

  /**
   * CSQ信号值 -> 描述
   */
  signalInfo(csq) {
    const v = parseInt(csq);
    if (v === 0) return { text: '-113dBm', level: 'NONE', pct: 0, color: '#9ca3af' };
    if (v === 1) return { text: '-111dBm', level: 'POOR', pct: 10, color: '#ef4444' };
    if (v <= 9) return { text: `${-109+v*2}dBm`, level: 'FAIR', pct: 25 + v*3, color: '#f59e0b' };
    if (v <= 14) return { text: `${-89+(v-10)*2}dBm`, level: 'GOOD', pct: 55 + (v-10)*3, color: '#266d00' };
    if (v <= 31) return { text: `${-69+(v-15)*2}dBm`, level: 'EXCELLENT', pct: 80 + (v-15), color: '#266d00' };
    return { text: '未知', level: 'N/A', pct: 0, color: '#9ca3af' };
  },

  /** 网络注册状态文本 */
  regStatus(n) {
    const m = ['未注册', '已注册(本地)', '搜索中', '注册被拒', '未知', '已注册(漫游)'];
    return m[n] || `状态${n}`;
  },

  /**
   * HTML转义
   */
  escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  },

  /**
   * 防抖函数
   */
  debounce(fn, delay = 300) {
    let timer;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn(...args), delay);
    };
  },
};

window.Utils = Utils;
