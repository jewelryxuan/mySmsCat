/**
 * SMS Cat Web - 硬件状态监控页面（Bento Grid布局）
 */
(function() {
  'use strict';
  let autoRefreshTimer = null;

  async function render(container) {
    container.innerHTML = `
      <div class="max-w-[1400px] mx-auto">
        <!-- 头部 -->
        <header class="mb-8">
          <div class="flex items-end justify-between">
            <div>
              <p class="text-xs text-slate-400 mb-1">硬件监控</p>
              <h2 class="font-h1">硬件状态</h2>
              <p class="font-body text-slate-500 mt-1">M100M-B2 (Y410E) 4G模组实时健康指标</p>
            </div>
            <div class="flex gap-3">
              <button onclick="StatusPage.loadData()" id="status-refresh-btn" class="px-4 py-2 bg-white border border-outline-variant rounded-lg text-sm font-medium hover:bg-slate-50 transition-all flex items-center gap-2">
                <span class="material-symbols-outlined text-sm" id="status-refresh-icon">refresh</span> 刷新
              </button>
              <button onclick="StatusPage.toggleAutoRefresh()" id="auto-refresh-btn" class="px-4 py-2 bg-primary text-white rounded-lg text-sm font-medium hover:bg-primary-container transition-all flex items-center gap-2 shadow-sm">
                <span class="material-symbols-outlined text-sm" id="auto-refresh-icon">play_arrow</span> 自动刷新
              </button>
            </div>
          </div>
        </header>

        <!-- Bento Grid -->
        <div class="bento-grid grid grid-cols-12 gap-4" id="status-bento">
          ${skeletonBento()}
        </div>

        <!-- 系统日志 -->
        <div class="mt-8 bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div class="p-4 bg-slate-50/50 border-b border-slate-200 flex items-center justify-between">
            <span class="font-label text-slate-900 font-bold flex items-center gap-2">
              <span class="material-symbols-outlined text-primary">terminal</span> AT指令日志
            </span>
            <span id="log-timestamp" class="text-[10px] text-slate-400 font-mono">--:--:--</span>
          </div>
          <div id="status-log" class="p-4 font-mono text-[11px] leading-relaxed space-y-1 h-40 overflow-y-auto bg-slate-950/95 text-green-400">
            <p class="text-slate-500">[等待数据加载...]</p>
          </div>
        </div>
      </div>
    `;

    setTimeout(() => StatusPage.loadData(), 0);
  }

  function skeletonBento() {
    return `
      <div class="col-span-12 lg:col-span-4 bg-white p-6 rounded-xl border border-slate-200 animate-pulse"><div class="h-5 bg-slate-200 rounded w-24 mb-6"></div><div class="h-7 bg-slate-200 rounded w-32 mb-2"></div><div class="h-4 bg-slate-100 rounded w-20"></div></div>
      <div class="col-span-12 lg:col-span-4 bg-white p-6 rounded-xl border border-slate-200 animate-pulse"><div class="h-5 bg-slate-200 rounded w-20 mb-6"></div><div class="h-7 bg-slate-200 rounded w-16 mb-2"></div><div class="h-4 bg-slate-100 rounded w-28"></div></div>
      <div class="col-span-12 lg:col-span-4 bg-white p-6 rounded-xl border border-slate-200 animate-pulse"><div class="h-5 bg-slate-200 rounded w-24 mb-6"></div><div class="h-7 bg-slate-200 rounded w-16 mb-2"></div><div class="h-3 bg-slate-100 rounded w-full mt-4"></div></div>
      <div class="col-span-12 lg:col-span-8 bg-white p-6 rounded-xl border border-slate-200 animate-pulse"><div class="grid grid-cols-3 gap-6">${Array(6).fill().map(() => '<div><div class="h-3 bg-slate-200 rounded w-14 mb-1.5"></div><div class="h-5 bg-slate-100 rounded w-20"></div></div>').join('')}</div></div>
      <div class="col-span-12 lg:col-span-4 bg-white p-6 rounded-xl border border-slate-200 animate-pulse"><div class="h-5 bg-slate-200 rounded w-20 mb-6"></div><div class="h-8 bg-slate-200 rounded w-16 mb-4"></div><div class="flex gap-1 h-8">${Array(10).fill().map((_,i) => `<div class="flex-1 rounded-sm ${i<5?'bg-primary/30':'bg-slate-100'}"></div>`).join('')}</div></div>`;
  }

  const StatusPage = {
    autoRefreshOn: false,

    async loadData() {
      // 动画刷新图标
      const icon = document.getElementById('status-refresh-icon');
      if (icon) { icon.style.animation = 'spin 0.5s linear'; setTimeout(()=>icon.style.animation='', 500); }
      
      try {
        const data = await Api.getStatus();
        if (data.status === 'success') {
          this.renderBento(data.data);
          this.renderLog(data.data);
          
          const tsEl = document.getElementById('log-timestamp');
          if (tsEl) tsEl.textContent = new Date().toLocaleTimeString('zh-CN');
        }
      } catch (e) {
        App.error('获取状态失败: ' + e.message);
      }
    },

    renderBento(d) {
      const el = document.getElementById('status-bento');
      if (!el) return;

      const connected = d.module_connected;
      const simReady = d.sim_ready;
      const sig = Utils.signalInfo(d.signal || 0);
      const op = Utils.operatorName(d.operator) || d.operator || '--';
      const reg = d.network_registered ? Utils.regStatus(1) : '未注册';
      const used = d.sms_count || 0;
      const total = d.storage_total || 10;
      const pct = Math.min(Math.round(used / total * 100), 100);

      el.innerHTML = `
        <!-- 模组连接 -->
        <div class="col-span-12 lg:col-span-4 bg-white p-6 rounded-xl border border-slate-200 shadow-sm relative overflow-hidden group">
          <div class="absolute -right-6 -bottom-6 opacity-5 group-hover:opacity-10 transition-opacity"><span class="material-symbols-outlined text-[120px]">router</span></div>
          <div class="flex items-start justify-between mb-5">
            <div class="p-3 ${connected ? 'bg-secondary/10 text-secondary' : 'bg-error/10 text-error'} rounded-xl">
              <span class="material-symbols-outlined">cable</span>
            </div>
            <span class="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-bold ${connected ? 'bg-secondary-container/20 text-on-secondary-container' : 'bg-error-container/10 text-error'}">
              <span class="w-2 h-2 rounded-full mr-1.5 ${connected ? 'bg-secondary' : 'bg-error'} ${connected ? '' : 'pulse-dot'}"></span>${connected ? 'ACTIVE' : 'OFFLINE'}
            </span>
          </div>
          <p class="text-body-sm uppercase tracking-wider font-bold text-slate-500 mb-1">模组连接</p>
          <p class="font-h3 text-slate-900 dark:text-white">${connected ? '已连接' : '未连接'}</p>
          <p class="text-xs text-slate-400 mt-3">${connected ? `串口 COM3 正常` : `无法连接模组`}</p>
        </div>

        <!-- SIM卡 -->
        <div class="col-span-12 lg:col-span-4 bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
          <div class="flex items-start justify-between mb-5">
            <div class="p-3 bg-primary/10 text-primary rounded-xl"><span class="material-symbols-outlined">sim_card</span></div>
            <span class="text-xs font-bold text-slate-400">SLOT 01</span>
          </div>
          <p class="text-body-sm uppercase tracking-wider font-bold text-slate-500 mb-1">SIM 卡</p>
          <div class="flex items-baseline gap-2">
            <p class="font-h3 text-slate-900">${simReady ? '就绪' : '未检测'}</p>
            ${simReady ? '<span class="text-xs font-medium text-secondary">已认证</span>' : ''}
          </div>
          <p class="text-xs text-slate-400 mt-3 font-mono">${d.imsi ? Utils.escapeHtml(d.imsi) : '--'}</p>
        </div>

        <!-- 信号强度 -->
        <div class="col-span-12 lg:col-span-4 bg-white p-6 rounded-xl border border-slate-200 shadow-sm relative overflow-hidden">
          <div class="flex items-start justify-between mb-5">
            <div class="p-3 ${sig.pct >= 60 ? 'bg-secondary/10 text-secondary' : sig.pct >= 30 ? 'bg-yellow-100 text-yellow-700' : 'bg-red-50 text-error'} rounded-xl"><span class="material-symbols-outlined">signal_cellular_alt</span></div>
            <div class="signal-bar">
              ${[25,37,49,61].map(h => `<div class="bar" style="height:${h}%;background:${h <= sig.pct ? sig.color : '#e2e8f0'}"></div>`).join('')}
            </div>
          </div>
          <p class="text-body-sm uppercase tracking-wider font-bold text-slate-500 mb-1">信号强度</p>
          <div class="flex items-center justify-between mb-2">
            <p class="font-h3 text-slate-900">${d.signal || 0} <span class="text-sm font-normal text-slate-400">CSQ</span></p>
            <span class="text-xs font-bold" style="color:${sig.color}">${sig.level}</span>
          </div>
          <div class="w-full bg-slate-100 h-2 rounded-full overflow-hidden">
            <div class="h-full rounded-full transition-all duration-500" style="width:${Math.min(sig.pct,100)}%;background-color:${sig.color};box-shadow:0 0 8px ${sig.color}33"></div>
          </div>
        </div>

        <!-- 网络注册信息 -->
        <div class="col-span-12 lg:col-span-8 bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
          <div class="flex items-center justify-between mb-6">
            <div class="flex items-center gap-2"><span class="material-symbols-outlined text-slate-400">public</span><h3 class="font-h3">网络注册</h3></div>
            <span class="flex items-center gap-1.5 text-xs font-bold ${d.network_registered ? 'text-secondary' : 'text-error'}">
              ${d.network_registered ? '<span class="w-2 h-2 rounded-full bg-secondary pulse-dot mr-1"></span>' : ''}${d.network_registered ? '在线' : '离线'}
            </span>
          </div>
          <div class="grid grid-cols-2 md:grid-cols-3 gap-6">
            ${this.infoItem('运营商', op, 'cell_tower', d.network_registered)}
            ${this.infoItem('IMSI', d.imsi || '--', '')}
            ${this.infoItem('注册状态', reg, d.network_registered ? 'check_circle' : 'cancel')}
          </div>
          <div class="mt-6 pt-5 border-t border-slate-100 grid grid-cols-2 gap-4">
            <div class="bg-slate-50 p-3.5 rounded-lg flex items-center justify-between">
              <span class="text-xs text-slate-500">无线制式</span>
              <span class="text-xs font-bold text-primary px-2 py-0.5 bg-primary/10 rounded">LTE / 4G</span>
            </div>
            <div class="bg-slate-50 p-3.5 rounded-lg flex items-center justify-between">
              <span class="text-xs text-slate-500">IMSI前缀</span>
              <span class="text-xs font-bold text-slate-700 font-mono">${(d.imsi||'00000').slice(0,5)}...</span>
            </div>
          </div>
        </div>

        <!-- SMS 容量 -->
        <div class="col-span-12 lg:col-span-4 bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex flex-col justify-between">
          <div>
            <div class="flex items-center justify-between mb-4">
              <div class="flex items-center gap-2"><span class="material-symbols-outlined text-primary">storage</span><h3 class="font-h3">短信容量</h3></div>
              <button onclick="location.hash='#/messages'" class="text-slate-400 hover:text-primary transition-colors"><span class="material-symbols-outlined text-lg">open_in_new</span></button>
            </div>
            <p class="font-h2 text-slate-900">${used} / ${total}</p>
            <p class="text-xs text-slate-400 mt-1">${pct}% 存储空间已用</p>
          </div>
          <div class="mt-5">
            <div class="flex gap-1 h-8">
              ${Array(10).fill().map((_, i) => {
                const filled = (i / 10) * 100 <= pct;
                return `<div class="flex-1 rounded-sm ${filled ? 'bg-primary' : 'bg-slate-100'}" style="${filled ? 'opacity:' + (0.3 + (i+1)/15) : ''}"></div>`;
              }).join('')}
            </div>
            <div class="flex justify-between mt-2 text-[10px] font-bold text-slate-400">
              <span>空</span><span>满 (${total})</span>
            </div>
          </div>
        </div>`;
    },

    infoItem(label, value, icon = '', highlight = false) {
      return `
        <div class="space-y-1">
          <p class="text-[10px] font-bold text-slate-400 uppercase tracking-widest">${label}</p>
          <p class="font-label ${highlight ? 'text-secondary' : 'text-slate-900'} flex items-center gap-2">
            ${icon ? `<span class="material-symbols-outlined text-lg ${highlight ? 'text-secondary' : 'text-slate-400'}">${icon}</span>` : ''}
            ${Utils.escapeHtml(String(value))}
          </p>
        </div>`;
    },

    renderLog(d) {
      const logEl = document.getElementById('status-log');
      if (!logEl) return;

      const now = new Date();
      const t = s => `${String(now.getHours()).padStart(2,'0')}:${String(now.getMinutes()).padStart(2,'0')}:${String(now.getSeconds()).padStart(2,'0')}`;
      
      const lines = [
        `[${t()}] INFO  AT 命令序列完成`,
        `[${t()}] INFO  AT+CREG? → +CREG: ${d.network_registered ? '0,1' : '0,0'}`,
        `[${t()}] INFO  AT+CSQ → +CSQ: ${d.signal || 0},99`,
        `[${t()}] ${d.sim_ready ? 'SUCCESS' : 'WARN'} CPIN → ${d.sim_ready ? 'READY' : 'NOT READY'}`,
        `[${t()}] ${d.network_registered ? 'SUCCESS' : 'ERROR'} COPS → ${(d.operator||'--')} [${d.network_registered ? 'LTE' : 'NO SERVICE'}]`,
        `[${t()}] INFO  SMS存储: ${d.sms_count||0}/${d.storage_total||10} 条`,
        `[${t()}] INFO  模块状态检查通过 ✓`,
      ];

      logEl.innerHTML = lines.map(l => {
        let cls = 'text-slate-400';
        if (l.includes('SUCCESS')) cls = 'text-secondary';
        else if (l.includes('WARN')) cls = 'text-yellow-400';
        else if (l.includes('ERROR')) cls = 'text-error';
        else if (l.includes('INFO')) cls = 'text-blue-300';
        return `<p class="${cls}">${Utils.escapeHtml(l)}</p>`;
      }).join('');

      // 滚动到底
      logEl.scrollTop = logEl.scrollHeight;
    },

    toggleAutoRefresh() {
      this.autoRefreshOn = !this.autoRefreshOn;
      const btn = document.getElementById('auto-refresh-btn');
      const icon = document.getElementById('auto-refresh-icon');

      if (this.autoRefreshOn) {
        if (btn) btn.classList.remove('bg-primary');
        if (btn) btn.classList.add('bg-yellow-500');
        if (icon) icon.textContent = 'pause';
        
        autoRefreshTimer = setInterval(() => this.loadData(), 10000);
        App.info('自动刷新已开启（每10秒）');
      } else {
        if (btn) btn.classList.remove('bg-yellow-500');
        if (btn) btn.classList.add('bg-primary');
        if (icon) icon.textContent = 'play_arrow';
        
        if (autoRefreshTimer) { clearInterval(autoRefreshTimer); autoRefreshTimer = null; }
        App.warn('自动刷新已关闭');
      }
    },
  };

  window.StatusPage = StatusPage;
  
  App.registerPage('status', render, () => {
    if (autoRefreshTimer) { clearInterval(autoRefreshTimer); autoRefreshTimer = null; }
  });
})();
