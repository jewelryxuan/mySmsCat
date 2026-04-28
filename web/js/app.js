/**
 * SMS Cat Web - 主应用
 * 路由系统 + 侧边栏管理 + Toast通知 + Modal弹窗 + 公共逻辑
 */

const App = {
  // 当前路由
  currentRoute: 'dashboard',
  // 页面标题映射
  titles: {
    dashboard: '仪表盘',
    send: '发送短信',
    messages: '消息记录',
    batch: '批量发送',
    status: '硬件状态',
  },
  // 页面初始化函数注册表
  pageInits: {},
  // 页面销毁函数注册表
  pageDestroys: {},
  // 自动刷新定时器
  refreshTimer: null,

  /**
   * 初始化应用
   */
  init() {
    this.bindHashChange();
    this.navigate();  // 处理初始hash
    // 注意：checkConnection 移到 navigate 之后由各页面自行触发，避免与页面加载并发竞争后端串口锁
    console.log('[App] SMS Cat Web initialized');
  },

  /** 绑定 hashchange 事件 */
  bindHashChange() {
    window.addEventListener('hashchange', () => this.navigate());
  },

  /** 导航到指定页面 */
  navigate() {
    const hash = location.hash.slice(2) || 'dashboard';
    const route = hash.split('?')[0];
    
    // 注：每次都重新渲染，确保刷新后内容正确显示
    // if (route === this.currentRoute && this.pageInits[route]) return;
    
    // 销毁旧页面
    this.destroyCurrentPage();
    
    this.currentRoute = route;
    
    // 更新侧边栏高亮
    this.updateSidebar(route);
    
    // 更新顶栏标题
    document.getElementById('page-title').textContent = this.titles[route] || 'SMS Cat';
    
    // 渲染新页面
    this.renderPage(route);
  },

  /** 更新侧边栏激活状态 */
  updateSidebar(route) {
    document.querySelectorAll('.nav-item').forEach(el => {
      const isActive = el.dataset.route === route;
      el.classList.toggle('active', isActive);
      if (isActive) {
        el.classList.add('bg-blue-50', 'text-blue-600', 'border-r-4', 'border-primary');
        el.classList.remove('text-slate-600', 'hover:bg-slate-50', 'rounded-r-xl');
      } else {
        el.classList.remove('bg-blue-50', 'text-blue-600', 'border-r-4', 'border-primary');
        el.classList.add('text-slate-600', 'hover:bg-slate-50', 'rounded-r-xl');
      }
    });
  },

  /** 渲染页面内容 */
  async renderPage(route) {
    const container = document.getElementById('app-content');
    container.innerHTML = this.loadingSkeleton();

    try {
      // 动态加载对应页面的 JS 模块
      if (!this.pageInits[route]) {
        await this.loadPageScript(route);
      }
      
      // 调用页面初始化函数
      if (this.pageInits[route]) {
        container.innerHTML = '';
        await this.pageInits[route](container);
        container.classList.add('page-enter');
        setTimeout(() => container.classList.remove('page-enter'), 300);
      } else {
        container.innerHTML = this.placeholderContent(route);
      }
    } catch (err) {
      console.error(`[App] 页面 ${route} 加载失败:`, err);
      container.innerHTML = this.errorContent(err.message);
    }
  },

  /** 动态加载页面脚本 */
  loadPageScript(route) {
    return new Promise((resolve, reject) => {
      const scriptMap = {
        dashboard: 'js/pages/dashboard.js',
        send: 'js/pages/send-sms.js',
        messages: 'js/pages/messages.js',
        batch: 'js/pages/batch-send.js',
        status: 'js/pages/status.js',
      };
      const src = scriptMap[route];
      if (!src) { resolve(); return; }
      
      // 检查是否已加载
      if (document.querySelector(`script[src="${src}"]`)) { resolve(); return; }
      
      const script = document.createElement('script');
      script.src = src + '?v=' + Date.now();  // 缓存破坏：开发阶段始终加载最新
      script.onload = () => {
        console.log(`[App] 页面脚本已加载: ${src}`);
        resolve();
      };
      script.onerror = () => reject(new Error(`无法加载 ${src}`));
      document.head.appendChild(script);
    });
  },

  /** 销毁当前页面 */
  destroyCurrentPage() {
    if (this.refreshTimer) {
      clearInterval(this.refreshTimer);
      this.refreshTimer = null;
    }
    const route = this.currentRoute;
    if (this.pageDestroys[route]) {
      this.pageDestroys[route]();
    }
  },

  /** 注册页面 */
  registerPage(route, initFn, destroyFn = null) {
    this.pageInits[route] = initFn;
    if (destroyFn) this.pageDestroys[route] = destroyFn;
  },

  /** 刷新当前页面 */
  refreshCurrentPage() {
    const icon = document.getElementById('refresh-icon');
    icon.style.animation = 'spin 0.5s linear';
    setTimeout(() => icon.style.animation = '', 500);
    
    if (this.pageInits[this.currentRoute]) {
      const container = document.getElementById('app-content');
      this.pageInits[this.currentRoute](container);
    }
  },

  /** 快速发短信 - 跳转到发送页 */
  quickSend() {
    location.hash = '#/send';
  },

  /** 检查后端连接状态 */
  async checkConnection() {
    const dot = document.getElementById('conn-dot');
    const footerStatus = document.getElementById('footer-status');
    try {
      const data = await Api.getStatus();
      if (data.status === 'success' && data.data.module_connected) {
        dot.className = 'w-2.5 h-2.5 rounded-full bg-green-500';
        const op = Utils.operatorName(data.data.operator);
        footerStatus.textContent = `${op} 在线`;
      } else {
        dot.className = 'w-2.5 h-2.5 rounded-full bg-yellow-400 pulse-dot';
        footerStatus.textContent = '模组未连接';
      }
    } catch (e) {
      dot.className = 'w-2.5 h-2.5 rounded-full bg-red-400';
      footerStatus.textContent = '离线';
    }
  },

  // ===== Toast 通知 =====

  showToast(message, type = 'info', duration = 3500) {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    
    const colors = {
      success: 'bg-secondary text-white border-l-4 border-secondary',
      error: 'bg-error text-white border-l-4 border-error',
      warning: 'bg-yellow-500 text-white border-l-4 border-yellow-600',
      info: 'bg-primary text-white border-l-4 border-primary',
    };
    const icons = {
      success: 'check_circle',
      error: 'error',
      warning: 'warning',
      info: 'info',
    };
    
    toast.className = `toast-enter pointer-events-auto max-w-sm rounded-lg shadow-lg px-5 py-3 flex items-center gap-3 ${colors[type] || colors.info}`;
    toast.innerHTML = `
      <span class="material-symbols-outlined text-[18px]">${icons[type] || icons.info}</span>
      <span class="text-sm font-medium">${Utils.escapeHtml(message)}</span>
    `;
    
    container.appendChild(toast);
    
    setTimeout(() => {
      toast.classList.remove('toast-enter');
      toast.classList.add('toast-exit');
      setTimeout(() => toast.remove(), 300);
    }, duration);
  },
  
  success(msg) { this.showToast(msg, 'success'); },
  error(msg) { this.showToast(msg, 'error'); },
  warn(msg) { this.showToast(msg, 'warning'); },
  info(msg) { this.showToast(msg, 'info'); },

  // ===== Modal 弹窗 =====

  showModal(options = {}) {
    const {
      title = '',
      content = '',
      type = 'default',     // default | confirm | danger
      size = 'md',          // sm | md | lg | xl
      showFooter = true,
      confirmText = '确认',
      cancelText = '取消',
      onConfirm = null,
      onCancel = null,
      closable = true,
    } = options;

    const container = document.getElementById('modal-container');
    const sizes = { sm: 'max-w-md', md: 'max-w-2xl', lg: 'max-w-3xl', xl: 'max-w-5xl' };
    
    container.innerHTML = `
      <div class="modal-backdrop fixed inset-0 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4" id="modal-backdrop">
        <div class="modal-content bg-white w-full ${sizes[size]} rounded-2xl shadow-2xl flex flex-col overflow-hidden max-h-[85vh]" onclick="event.stopPropagation()">
          <!-- Header -->
          <div class="px-6 py-4 border-b border-slate-100 flex items-center justify-between shrink-0">
            <h3 class="font-h3 text-slate-900">${Utils.escapeHtml(title)}</h3>
            ${closable ? `<button id="modal-close-btn" class="p-1.5 rounded-lg hover:bg-slate-100 transition-colors text-slate-400 hover:text-slate-600"><span class="material-symbols-outlined text-[20px]">close</span></button>` : ''}
          </div>
          <!-- Body -->
          <div class="flex-1 overflow-y-auto p-6" id="modal-body">${content}</div>
          ${showFooter ? `
          <div class="px-6 py-4 border-t border-slate-100 bg-slate-50/50 flex items-center justify-end gap-3 shrink-0">
            <button id="modal-cancel-btn" class="px-5 py-2 rounded-lg text-sm font-medium text-slate-600 hover:bg-slate-200/60 transition-colors">${cancelText}</button>
            <button id="modal-confirm-btn" class="px-5 py-2 rounded-lg text-sm font-medium text-white transition-all ${
              type === 'danger' ? 'bg-error hover:bg-red-700' : 'bg-primary hover:bg-primary-container'
            }">${confirmText}</button>
          </div>` : ''}
        </div>
      </div>
    `;
    
    container.classList.remove('hidden');
    
    const backdrop = document.getElementById('modal-backdrop');
    const closeBtn = document.getElementById('modal-close-btn');
    const confirmBtn = document.getElementById('modal-confirm-btn');
    const cancelBtn = document.getElementById('modal-cancel-btn');
    
    const closeModal = () => {
      container.innerHTML = '';
      container.classList.add('hidden');
      if (onCancel) onCancel();
    };
    
    if (closeBtn) closeBtn.onclick = closeModal;
    if (cancelBtn) cancelBtn.onclick = closeModal;
    if (backdrop) backdrop.onclick = closable ? closeModal : null;
    if (confirmBtn) {
      confirmBtn.onclick = () => {
        if (onConfirm) onConfirm();
        else closeModal();
      };
    }
    
    // ESC 关闭
    const escHandler = (e) => {
      if (e.key === 'Escape' && closable) { closeModal(); document.removeEventListener('keydown', escHandler); }
    };
    document.addEventListener('keydown', escHandler);
  },

  /** 确认弹窗 */
  confirm(title, message, onConfirm) {
    this.showModal({
      title, type: 'confirm', size: 'sm',
      content: `<p class="text-sm text-slate-600">${message}</p>`,
      onConfirm: () => { onConfirm(); this.closeModal(); },
    });
  },

  /** 关闭Modal */
  closeModal() {
    const container = document.getElementById('modal-container');
    container.innerHTML = '';
    container.classList.add('hidden');
  },

  // ===== 骨架屏 & 占位内容 =====

  loadingSkeleton() {
    return `
      <div class="animate-pulse space-y-6 p-6">
        <div class="h-8 bg-slate-200 rounded-lg w-48"></div>
        <div class="grid grid-cols-3 gap-6">
          <div class="bg-white rounded-xl border border-slate-100 p-6 h-40 shadow-sm">
            <div class="h-4 bg-slate-200 rounded w-24 mb-4"></div>
            <div class="h-8 bg-slate-200 rounded w-32 mb-2"></div>
            <div class="h-3 bg-slate-100 rounded w-20"></div>
          </div>
          <div class="bg-white rounded-xl border border-slate-100 p-6 h-40 shadow-sm">
            <div class="h-4 bg-slate-200 rounded w-24 mb-4"></div>
            <div class="h-8 bg-slate-200 rounded w-32 mb-2"></div>
            <div class="h-3 bg-slate-100 rounded w-20"></div>
          </div>
          <div class="bg-white rounded-xl border border-slate-100 p-6 h-40 shadow-sm">
            <div class="h-4 bg-slate-200 rounded w-24 mb-4"></div>
            <div class="h-8 bg-slate-200 rounded w-32 mb-2"></div>
            <div class="h-3 bg-slate-100 rounded w-20"></div>
          </div>
        </div>
        <div class="bg-white rounded-xl border border-slate-100 p-6 h-64 shadow-sm">
          <div class="h-4 bg-slate-200 rounded w-32 mb-4"></div>
          <div class="space-y-3">
            <div class="h-12 bg-slate-100 rounded"></div>
            <div class="h-12 bg-slate-100 rounded"></div>
            <div class="h-12 bg-slate-100 rounded w-2/3"></div>
          </div>
        </div>
      </div>`;
  },

  placeholderContent(route) {
    return `
      <div class="flex items-center justify-center min-h-[400px]">
        <div class="text-center">
          <span class="material-symbols-outlined text-6xl text-slate-200">construction</span>
          <p class="mt-4 text-slate-500 font-label">${route} 页面正在开发中...</p>
        </div>
      </div>`;
  },

  errorContent(msg) {
    return `
      <div class="flex items-center justify-center min-h-[400px]">
        <div class="text-center">
          <span class="material-symbols-outlined text-6xl text-red-200">error</span>
          <p class="mt-4 text-error font-label">出错了</p>
          <p class="mt-2 text-sm text-slate-500 max-w-md">${Utils.escapeHtml(msg)}</p>
          <button onclick="App.refreshCurrentPage()" class="mt-4 px-4 py-2 bg-primary text-white rounded-lg text-sm">重试</button>
        </div>
      </div>`;
  },
};

// 启动应用
document.addEventListener('DOMContentLoaded', () => App.init());

window.App = App;
