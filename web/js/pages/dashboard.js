/**
 * SMS Cat Web - Dashboard 仪表盘页面
 */
(function() {
  'use strict';

  async function render(container) {
    container.innerHTML = `
      <!-- 页面头部 -->
      <div class="max-w-[1400px] mx-auto space-y-gutter-grid">
        <section class="flex items-end justify-between mb-4">
          <div>
            <h2 class="font-h1 text-h1">系统概览</h2>
            <p class="font-body text-on-surface-variant mt-1">实时模组状态和短信统计</p>
          </div>
          <button onclick="Dashboard.loadData()" class="bg-white border border-outline-variant px-4 py-2 rounded text-label hover:bg-surface-container transition-colors flex items-center gap-2">
            <span class="material-symbols-outlined text-base">refresh</span> 刷新数据
          </button>
        </section>

        <!-- Bento Grid 状态区 -->
        <div class="grid grid-cols-12 gap-gutter-grid" id="dash-status-grid">
          ${statusSkeleton()}
        </div>

        <!-- 最近消息 -->
        <div class="bg-white rounded-xl shadow-[0_2px_8px_rgba(0,0,0,0.06)] border border-slate-100 overflow-hidden">
          <div class="p-padding-card border-b border-slate-50 flex items-center justify-between">
            <h3 class="font-h3 flex items-center gap-2">
              <span class="material-symbols-outlined text-slate-400">list_alt</span> 最近消息
            </h3>
            <a href="#/messages" class="text-primary text-label font-semibold hover:underline">查看全部</a>
          </div>
          <div id="dash-recent-messages" class="divide-y divide-slate-50">
            ${messageSkeleton(3)}
          </div>
        </div>

        <!-- 快捷操作卡 -->
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-gutter-grid">
          <div onclick="location.hash='#/send'" class="bg-white p-6 rounded-xl border border-slate-100 cursor-pointer hover:shadow-md hover:border-primary/20 transition-all group">
            <div class="flex items-center gap-3 mb-3">
              <div class="w-10 h-10 rounded-full bg-primary/10 flex items-center justify-center text-primary group-hover:bg-primary group-hover:text-white transition-all">
                <span class="material-symbols-outlined">send</span>
              </div>
              <span class="font-semibold text-sm">发送短信</span>
            </div>
            <p class="text-xs text-slate-500">快速编写并发送单条中文/英文短信</p>
          </div>
          <div onclick="location.hash='#/batch'" class="bg-white p-6 rounded-xl border border-slate-100 cursor-pointer hover:shadow-md hover:border-secondary/20 transition-all group">
            <div class="flex items-center gap-3 mb-3">
              <div class="w-10 h-10 rounded-full bg-secondary/10 flex items-center justify-center text-secondary group-hover:bg-secondary group-hover:text-white transition-all">
                <span class="material-symbols-outlined">layers</span>
              </div>
              <span class="font-semibold text-sm">批量发送</span>
            </div>
            <p class="text-xs text-slate-500">上传文件或手动输入批量发送多条</p>
          </div>
          <div onclick="location.hash='#/messages'" class="bg-white p-6 rounded-xl border border-slate-100 cursor-pointer hover:shadow-md hover:border-error/20 transition-all group">
            <div class="flex items-center gap-3 mb-3">
              <div class="w-10 h-10 rounded-full bg-error/10 flex items-center justify-center text-error group-hover:bg-error group-hover:text-white transition-all">
                <span class="material-symbols-outlined">delete_sweep</span>
              </div>
              <span class="font-semibold text-sm">管理消息</span>
            </div>
            <p class="text-xs text-slate-500">查看、删除已存储的收发短信</p>
          </div>
        </div>
      </div>
    `;

    // 加载真实数据（延迟到下一帧，避免与Tailwind CDN和初始渲染竞争）
    setTimeout(() => Dashboard.loadData(), 0);
  }

  function statusSkeleton() {
    return `
      <!-- 模组状态 -->
      <div class="col-span-12 lg:col-span-7 bg-white p-padding-card rounded-xl shadow-[0_2px_8px_rgba(0,0,0,0.06)] border border-slate-100 overflow-hidden">
        <div class="animate-pulse space-y-4">
          <div class="h-5 bg-slate-200 rounded w-28"></div>
          <div class="grid grid-cols-2 md:grid-cols-4 gap-6">
            ${[1,2,3,4].map(() => `<div><div class="h-3 bg-slate-200 rounded w-16 mb-2"></div><div class="h-6 bg-slate-200 rounded w-24"></div></div>`).join('')}
          </div>
          <div class="h-1.5 bg-slate-100 rounded-full mt-4"><div class="h-full bg-slate-200 w-full rounded-full"></div></div>
        </div>
      </div>
      <!-- 统计 -->
      <div class="col-span-12 lg:col-span-5 bg-white p-padding-card rounded-xl shadow-[0_2px_8px_rgba(0,0,0,0.06)] border border-slate-100 animate-pulse">
        <div class="h-5 bg-slate-200 rounded w-24 mb-6"></div>
        <div class="flex items-center justify-center py-8"><div class="w-32 h-32 rounded-full bg-slate-100"></div></div>
        <div class="grid grid-cols-2 gap-4">${[1,2].map(() => '<div class="h-16 bg-slate-50 rounded-lg"></div>').join('')}</div>
      </div>`;
  }

  function messageSkeleton(n) {
    return Array(n).fill().map((_, i) => `
      <div class="px-6 py-4 animate-pulse flex items-center gap-4">
        <div class="w-10 h-10 bg-slate-100 rounded-lg shrink-0"></div>
        <div class="flex-1 min-w-0 space-y-2">
          <div class="h-4 bg-slate-200 rounded w-40"></div>
          <div class="h-3 bg-slate-100 rounded w-64"></div>
        </div>
        <div class="h-6 bg-slate-100 rounded-full w-16 shrink-0"></div>
      </div>`).join('');
  }

  const Dashboard = {
    async loadData() {
      try {
        console.log('[Dashboard] 开始加载数据（合并接口）...');
        
        // 一次请求获取所有数据（状态 + 消息列表）
        const dashData = await Api.getDashboard();
        console.log('[Dashboard] 合并数据:', dashData);

        if (dashData && dashData.status === 'success' && dashData.data) {
          const data = dashData.data;
          
          // 渲染状态卡片
          if (data.status) {
            this.renderStatus(data.status);
            this.updateFooterStatus(data.status);
          }
          
          // 渲染消息列表
          if (data.messages) {
            this.renderMessages({
              messages: data.messages,
              received_count: data.received_count || 0,
              sent_count: data.sent_count || 0,
            });
          }
        } else {
          // 合并接口失败，显示错误
          this.renderStatusError(dashData?.message || '数据加载失败');
        }
      } catch (e) {
        console.error('[Dashboard] 加载异常:', e);
        this.renderStatusError(e.message);
      }
    },

    renderStatusError(errMsg) {
      const grid = document.getElementById('dash-status-grid');
      if (!grid) return;
      grid.innerHTML = `
        <div class="col-span-12 bg-red-50 border border-red-200 rounded-xl p-6">
          <div class="flex items-center gap-3 text-error">
            <span class="material-symbols-outlined">error</span>
            <div>
              <p class="font-semibold text-sm">无法连接到后端服务</p>
              <p class="text-xs mt-1 opacity-70">${Utils.escapeHtml(errMsg)}</p>
              <p class="text-xs mt-1 opacity-50">请确认后端 API 服务 (http://localhost:8000) 已启动</p>
            </div>
          </div>
        </div>`;
    },

    /** 更新底部状态栏（复用已请求的数据） */
    updateFooterStatus(data) {
      const dot = document.getElementById('conn-dot');
      const footerStatus = document.getElementById('footer-status');
      if (!dot || !footerStatus) return;

      if (data.module_connected) {
        dot.className = 'w-2.5 h-2.5 rounded-full bg-green-500';
        const op = Utils.operatorName(data.operator);
        footerStatus.textContent = `${op} 在线`;
      } else {
        dot.className = 'w-2.5 h-2.5 rounded-full bg-yellow-400 pulse-dot';
        footerStatus.textContent = '模组未连接';
      }
    },

    renderStatus(data) {
      const grid = document.getElementById('dash-status-grid');
      if (!grid) return;

      const connected = data.module_connected;
      const simReady = data.sim_ready;
      const op = Utils.operatorName(data.operator) || data.operator || '--';
      const sig = Utils.signalInfo(data.signal || 0);

      grid.innerHTML = `
        <!-- 模组状态卡片 -->
        <div class="col-span-12 lg:col-span-7 bg-white p-padding-card rounded-xl shadow-[0_2px_8px_rgba(0,0,0,0.06)] border border-slate-100 relative overflow-hidden group">
          <div class="absolute top-0 right-0 p-4 opacity-5 group-hover:opacity-10 transition-opacity">
            <span class="material-symbols-outlined text-[120px]">hub</span>
          </div>
          <div class="flex items-center justify-between mb-6">
            <div class="flex items-center gap-3">
              <div class="w-10 h-10 rounded-full ${connected ? 'bg-secondary-container/20 text-secondary' : 'bg-red-50 text-error'} flex items-center justify-center">
                <span class="material-symbols-outlined">${connected ? 'settings_remote' : 'link_off'}</span>
              </div>
              <h3 class="font-h3">模块状态</h3>
            </div>
            <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${connected ? 'bg-secondary-container/20 text-on-secondary-container' : 'bg-error-container/10 text-error'}">
              <span class="w-2 h-2 rounded-full mr-2 ${connected ? 'bg-secondary' : 'bg-error'} ${connected ? '' : 'pulse-dot'}"></span>${connected ? '在线' : '离线'}
            </span>
          </div>
          <div class="grid grid-cols-2 md:grid-cols-4 gap-6">
            ${this.statItem('SIM 卡', simReady ? '就绪' : '未插入', 'sim_card', simReady ? 'text-secondary' : 'text-error')}
            ${this.statItem('运营商', op, 'apartment')}
            ${this.statItem('信号强度', `${data.signal} CSQ`, 'signal_cellular_alt', sig.pct >= 60 ? 'text-secondary' : sig.pct >= 30 ? 'text-yellow-600' : 'text-error')}
            ${this.statItem('存储短信', `${data.sms_count || 0}/${data.storage_total || 10}`, 'sms')}
          </div>
          <div class="mt-6 pt-4 border-t border-slate-50">
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs text-slate-500 font-medium">信号质量</span>
              <span class="text-xs font-bold" style="color:${sig.color}">${sig.level}</span>
            </div>
            <div class="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
              <div class="h-full rounded-full transition-all duration-500" style="width:${sig.pct}%;background-color:${sig.color}"></div>
            </div>
          </div>
        </div>

        <!-- SMS 统计卡片 -->
        <div class="col-span-12 lg:col-span-5 bg-white p-padding-card rounded-xl shadow-[0_2px_8px_rgba(0,0,0,0.06)] border border-slate-100 flex flex-col">
          <div class="flex items-center justify-between mb-4">
            <div class="flex items-center gap-3">
              <div class="w-10 h-10 rounded-full bg-primary-container/10 flex items-center justify-center text-primary">
                <span class="material-symbols-outlined">analytics</span>
              </div>
              <h3 class="font-h3">短信统计</h3>
            </div>
          </div>
          <div class="flex-1 flex flex-col justify-between">
            <div class="flex items-center justify-center py-4 relative">
              <svg class="w-32 h-32 transform -rotate-90">
                <circle cx="64" cy="64" fill="transparent" r="50" stroke="#f1f5f9" stroke-width="12"/>
                <circle cx="64" cy="64" fill="transparent" r="50" stroke="#0057c2" stroke-dasharray="314.15" stroke-dashoffset="157" stroke-linecap="round" stroke-width="12"/>
              </svg>
              <div class="absolute inset-0 flex flex-col items-center justify-center">
                <span id="dash-total-count" class="text-2xl font-bold text-slate-800">--</span>
                <span class="text-[10px] uppercase font-bold text-slate-400 tracking-tighter">总消息数</span>
              </div>
            </div>
            <div class="grid grid-cols-2 gap-4 mt-2">
              <div class="bg-slate-50 p-3 rounded-lg border border-slate-100">
                <div class="flex items-center gap-2 mb-1"><div class="w-2 h-2 rounded-full bg-primary"></div><span class="text-xs text-slate-500 font-medium">已读/接收</span></div>
                <span id="dash-read-count" class="text-xl font-bold text-slate-800">--</span>
              </div>
              <div class="bg-slate-50 p-3 rounded-lg border border-slate-100">
                <div class="flex items-center gap-2 mb-1"><div class="w-2 h-2 rounded-full bg-slate-300"></div><span class="text-xs text-slate-500 font-medium">未读</span></div>
                <span id="dash-unread-count" class="text-xl font-bold text-slate-800">--</span>
              </div>
            </div>
          </div>
        </div>`;
    },

    statItem(label, value, icon, valueColor = 'text-slate-800') {
      return `
        <div class="space-y-1">
          <p class="text-xs text-slate-500 font-medium">${label}</p>
          <div class="flex items-center gap-2">
            <span class="material-symbols-outlined text-slate-400 text-lg">${icon}</span>
            <span class="font-semibold ${valueColor}">${Utils.escapeHtml(value)}</span>
          </div>
        </div>`;
    },

    renderMessages(data) {
      const container = document.getElementById('dash-recent-messages');
      if (!container) return;
      
      const msgs = data.messages || [];
      const total = msgs.length;
      const recvCount = data.received_count || 0;
      const sentCount = data.sent_count || 0;
      
      // 更新统计数字
      const totalEl = document.getElementById('dash-total-count');
      const readEl = document.getElementById('dash-read-count');
      const unreadEl = document.getElementById('dash-unread-count');
      if (totalEl) totalEl.textContent = total;
      if (readEl) readEl.textContent = recvCount;
      if (unreadEl) unreadEl.textContent = sentCount;

      if (total === 0) {
        container.innerHTML = `<div class="px-6 py-12 text-center text-slate-400"><span class="material-symbols-outlined text-4xl block mb-2">inbox</span><p class="text-sm">暂无消息记录</p></div>`;
        return;
      }

      const recent = msgs.slice(-5).reverse();
      container.innerHTML = recent.map(m => {
        const time = Utils.formatSmsTime(m.timestamp);
        const preview = m.content ? (m.content.length > 40 ? m.content.slice(0, 40) + '...' : m.content) : '';
        const phone = Utils.maskPhone(m.sender || m.number || '');
        return `
          <div class="px-6 py-4 flex items-center gap-4 hover:bg-slate-50/80 transition-colors cursor-pointer" onclick="App.showModal({title:'消息详情', content:'<p class=\\'text-sm text-slate-600 whitespace-pre-wrap\\'>${Utils.escapeHtml(m.content || '(空)')}</p><div class=\\'mt-4 text-xs text-slate-400\\'>${time}<br/>来自: ${Utils.escapeHtml(m.sender || '')}\\'</div>', size:'md'})}">
            <div class="w-10 h-10 rounded-full bg-blue-50 flex items-center justify-center text-primary shrink-0">
              <span class="material-symbols-outlined text-lg">${m.status === 'REC UNREAD' || m.status?.startsWith('REC') ? 'inbox' : 'outbox'}</span>
            </div>
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2 mb-1">
                <span class="font-semibold text-sm text-slate-800">${phone}</span>
                <span class="px-1.5 py-0.5 rounded text-[10px] font-bold ${m.status?.startsWith('REC') ? 'bg-green-50 text-green-700 border border-green-100' : 'bg-blue-50 text-blue-700 border border-blue-100'}">${m.status || '未知'}</span>
              </div>
              <p class="text-sm text-slate-500 truncate italic">${Utils.escapeHtml(preview)}</p>
            </div>
            <span class="text-xs text-slate-400 shrink-0">${time.split(' ')[1] || ''}</span>
          </div>`;
      }).join('');
    },
  };

  window.Dashboard = Dashboard;
  
  // 注册页面
  App.registerPage('dashboard', render);
})();
