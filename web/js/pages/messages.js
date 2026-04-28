/**
 * SMS Cat Web - 消息记录页面
 */
(function() {
  'use strict';

  let allMessages = [];

  async function render(container) {
    container.innerHTML = `
      <div class="max-w-5xl mx-auto flex flex-col">
        <!-- 头部 + 筛选（固定不滚动） -->
        <div class="shrink-0 pb-4 border-b border-slate-100">
          <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-4">
            <div>
              <h2 class="font-h2 text-on-surface">消息历史</h2>
              <p class="font-body-sm text-outline mt-1">查看和管理所有收发短信记录</p>
            </div>
            <div class="flex items-center gap-2 bg-white p-1 rounded-xl shadow-sm border border-slate-200">
              <button onclick="MessagesPage.setFilter('all')" data-filter="all" class="filter-btn px-4 py-2 text-sm font-semibold bg-primary text-white rounded-lg transition-all">全部</button>
              <button onclick="MessagesPage.setFilter('received')" data-filter="received" class="filter-btn px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50 rounded-lg transition-all">接收</button>
              <button onclick="MessagesPage.setFilter('sent')" data-filter="sent" class="filter-btn px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50 rounded-lg transition-all">发送</button>
            </div>
          </div>

          <!-- 操作栏 -->
          <div class="flex items-center justify-between">
            <div class="relative w-full max-w-xs">
              <span class="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-lg">search</span>
              <input id="msg-search" type="text" placeholder="搜索手机号或内容..." 
                class="w-full pl-10 pr-4 py-2 bg-white border border-slate-200 rounded-lg text-sm focus:ring-2 focus:ring-primary focus:border-primary outline-none"
                oninput="MessagesPage.onSearch(this.value)"/>
            </div>
            <button id="btn-delete-all" onclick="MessagesPage.confirmDeleteAll()" 
              class="ml-4 px-4 py-2 border border-error/30 rounded-lg text-error text-sm font-medium hover:bg-error-container/10 transition-colors hidden">
              <span class="material-symbols-outlined text-[16px] align-middle mr-1">delete_sweep</span>清空全部
            </button>
          </div>
        </div>

        <!-- 消息列表（自适应剩余空间，内容超出时自动显示滚动条） -->
        <div id="messages-scroll" class="flex-1 min-h-0 overflow-y-auto pt-4">
          <div id="messages-list" class="space-y-4">
            ${skeletonCards(4)}
          </div>

          <!-- 空状态（放在scroll区域内） -->
          <div id="messages-empty" class="hidden py-20 text-center">
            <span class="material-symbols-outlined text-6xl text-slate-200 block mb-3">inbox</span>
            <p class="text-slate-500">暂无消息记录</p>
            <a href="#/send" class="inline-block mt-3 text-primary hover:underline text-sm">去发一条短信</a>
          </div>
        </div>
      </div>
    `;

    // 加载数据
    await MessagesPage.loadMessages();

    // 动态计算消息列表滚动区域高度（确保头部固定，列表区域独立滚动）
    MessagesPage.adjustScrollHeight();
    window.addEventListener('resize', () => MessagesPage.adjustScrollHeight());
  }

  function skeletonCards(n) {
    return Array(n).fill().map(() => `
      <div class="bg-white p-padding-card rounded-xl border border-slate-200 animate-pulse shadow-[0_2px_8px_rgba(0,0,0,0.06)]">
        <div class="flex items-start gap-5">
          <div class="w-10 h-10 bg-slate-100 rounded-lg shrink-0"></div>
          <div class="flex-1 space-y-2">
            <div class="h-5 bg-slate-200 rounded w-44"></div>
            <div class="h-3.5 bg-slate-100 rounded w-full"></div>
            <div class="h-3.5 bg-slate-100 rounded w-2/3"></div>
          </div>
          <div class="h-7 bg-slate-100 rounded-full w-16 shrink-0"></div>
        </div>
      </div>`).join('');
  }

  const MessagesPage = {
    filter: 'all',
    searchQuery: '',

    adjustScrollHeight() {
      /* 根据可视区域动态设置滚动容器高度，实现：
         - 头部/筛选栏始终固定在顶部
         - 消息列表区域独立可滚动
         - 内容少时不显示滚动条，内容多时自动出现 */
      const scrollEl = document.getElementById('messages-scroll');
      const headerEl = scrollEl ? scrollEl.previousElementSibling : null;
      if (!scrollEl || !headerEl) return;

      // 可用高度 = 窗口高度 - 顶栏高度 - 主内容区padding
      const vh = window.innerHeight;
      const headerBar = 56;       // 顶栏 h-14 = 56px
      const mainPadding = 48;     // #app-content 的 p-margin-page (24px * 2)
      const headerHeight = headerEl.offsetHeight;  // 动态获取头部区域实际高度
      const available = vh - headerBar - mainPadding;

      scrollEl.style.maxHeight = `${available - headerHeight}px`;
    },

    async loadMessages() {
      try {
        const data = await Api.getSmsList();
        allMessages = (data.data?.messages || []).map((m, i) => ({ ...m, _index: i }));
        this.renderList();
        
        const btn = document.getElementById('btn-delete-all');
        if (btn) btn.classList.toggle('hidden', allMessages.length === 0);
      } catch (e) {
        App.error('加载失败: ' + e.message);
      }
    },

    setFilter(f) {
      this.filter = f;
      document.querySelectorAll('.filter-btn').forEach(btn => {
        const isActive = btn.dataset.filter === f;
        btn.className = `filter-btn px-4 py-2 text-sm ${isActive ? 'font-semibold bg-primary text-white' : 'font-medium text-slate-600 hover:bg-slate-50'} rounded-lg transition-all`;
      });
      this.renderList();
    },

    onSearch(q) {
      this.searchQuery = q.toLowerCase();
      this.renderList();
    },

    getFiltered() {
      let msgs = [...allMessages];
      
      if (this.filter === 'received') {
        msgs = msgs.filter(m => m.direction !== 'sent' && m.status?.startsWith('REC'));
      } else if (this.filter === 'sent') {
        // 匹配本地发送记录（direction=sent）或SIM卡中的已发送（STO SENT/UNSENT）
        msgs = msgs.filter(m => m.direction === 'sent' || m.status === 'STO UNSENT' || m.status?.startsWith('STO'));
      }
      // filter='all' 不过滤
      
      if (this.searchQuery) {
        const q = this.searchQuery;
        msgs = msgs.filter(m =>
          (m.sender || '').toLowerCase().includes(q) || 
          (m.number || '').toLowerCase().includes(q) ||
          (m.phone || '').toLowerCase().includes(q) ||
          (m.content || '').toLowerCase().includes(q)
        );
      }
      
      return msgs;  // 后端已按时间倒序返回，无需再reverse
    },

    renderList() {
      const listEl = document.getElementById('messages-list');
      const emptyEl = document.getElementById('messages-empty');
      const pagEl = document.getElementById('messages-pagination');
      if (!listEl) return;

      const filtered = this.getFiltered();

      if (filtered.length === 0 && allMessages.length === 0) {
        listEl.innerHTML = '';
        emptyEl.classList.remove('hidden');
        if (pagEl) pagEl.classList.add('hidden');
        return;
      }

      emptyEl.classList.add('hidden');
      
      if (filtered.length === 0) {
        listEl.innerHTML = `<div class="py-12 text-center"><p class="text-slate-400 text-sm">没有匹配的消息</p></div>`;
        return;
      }

      // 只显示前50条（前端分页）
      const display = filtered.slice(0, 50);
      listEl.innerHTML = display.map((m, idx) => {
        // 时间格式兼容：优先用SIM卡time格式，其次用ISO timestamp
        const time = Utils.formatSmsTime(m.time || m.timestamp || '');
        const preview = m.content ? (m.content.length > 80 ? m.content.slice(0, 80) + '...' : m.content) : '';
        const isSent = m.direction === 'sent' || (!m.status?.startsWith('REC') && (m.status?.startsWith('STO') || false));
        // 发送记录用phone字段，接收记录用sender字段
        const phone = m.phone || m.sender || m.number || '未知';
        const isReceived = !isSent;
        const statusColor = isReceived ? 'text-green-700' : 'text-blue-700';
        const statusBg = isReceived ? 'bg-green-50' : 'bg-blue-50';
        const statusBorder = isReceived ? 'border-green-100' : 'border-blue-100';
        const statusText = isSent ? '已发送' : (m.status?.replace('REC ', '').replace('STO ', '') || '收到');
        // 发送记录显示"发送至"，接收显示手机号
        const phoneLabel = isSent ? `发送至 ${Utils.maskPhone(phone)}` : Utils.maskPhone(phone);

        return `
        <div class="bg-white p-padding-card rounded-xl border border-slate-200 shadow-[0_2px_8px_rgba(0,0,0,0.06)] hover:shadow-[0_4px_12px_rgba(0,0,0,0.10)] transition-shadow group">
          <div class="flex items-start justify-between gap-6">
            <div class="flex items-start gap-5 min-w-0 flex-1 cursor-pointer" onclick="MessagesPage.showDetail(${JSON.stringify(m).replace(/"/g, '&quot;')})">
              <div class="flex flex-col items-center shrink-0">
                <span class="text-label-sm text-slate-400">#${m.id || (m._index !== undefined ? m._index + 1 : idx + 1)}</span>
                <div class="mt-2 w-10 h-10 rounded-full ${isReceived ? 'bg-green-50 text-secondary' : 'bg-blue-50 text-primary'} flex items-center justify-center">
                  <span class="material-symbols-outlined">${isReceived ? 'inbox' : 'outbox'}</span>
                </div>
              </div>
              <div class="min-w-0 flex-1">
                <div class="flex items-center gap-2 mb-1">
                  <span class="font-h3 text-on-surface">${phoneLabel}</span>
                  <span class="px-2 py-0.5 rounded ${statusBg} ${statusColor} text-[10px] font-bold uppercase tracking-wider border ${statusBorder}">${statusText}</span>
                </div>
                <p class="font-body-sm text-on-surface-variant mb-2">${time}</p>
                <p class="font-body text-on-surface-variant line-clamp-2 whitespace-pre-wrap break-all">${Utils.escapeHtml(preview)}</p>
              </div>
            </div>
            <div class="flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity shrink-0">
              <button onclick="event.stopPropagation(); MessagesPage.showDetail(${JSON.stringify(m).replace(/"/g, '&quot;')})"
                class="flex items-center gap-1.5 px-3 py-2 border border-outline-variant rounded-lg text-sm font-semibold text-primary hover:bg-slate-50 transition-colors">
                <span class="material-symbols-outlined text-[16px]">visibility</span> 查看
              </button>
              ${isSent ? '' : `
              <button onclick="event.stopPropagation(); MessagesPage.confirmDelete(${m.index ?? m._index}, '${Utils.maskPhone(phone)}')"
                class="flex items-center gap-1.5 px-3 py-2 border border-error/20 rounded-lg text-sm font-semibold text-error hover:bg-error-container/10 transition-colors">
                <span class="material-symbols-outlined text-[16px]">delete</span> 删除
              </button>`}
            </div>
          </div>
        </div>`;
      }).join('');
    },

    showDetail(msg) {
      const time = Utils.formatSmsTime(msg.time || msg.timestamp || '');
      const phone = msg.phone || msg.sender || msg.number || '';
      const isSent = msg.direction === 'sent' || (!msg.status?.startsWith('REC') && (msg.status?.startsWith('STO') || false));
      const isReceived = !isSent;
      const phoneLabel = isSent ? `收件人: ${phone}` : `发件人: ${phone}`;

      App.showModal({
        title: isReceived ? '收到短信详情' : '短信详情',
        size: 'md',
        content: `
          <div class="space-y-5">
            <!-- 气泡 -->
            <div class="flex ${isReceived ? 'justify-start' : 'justify-end'}">
              <div class="${isReceived ? 'bg-slate-100 text-slate-800 rounded-l-xl rounded-br-xl' : 'bg-primary text-white rounded-r-xl rounded-bl-xl'} p-5 max-w-[85%] shadow-md">
                <p class="whitespace-pre-wrap leading-relaxed">${Utils.escapeHtml(msg.content || '(空内容)')}</p>
              </div>
            </div>
            
            <!-- 信息网格 -->
            <div class="grid grid-cols-3 gap-4 p-5 bg-slate-50 rounded-xl border border-slate-200/50">
              <div><p class="text-[10px] uppercase font-bold text-slate-400 mb-1">时间</p><p class="text-sm font-semibold text-slate-700">${time}</p></div>
              <div><p class="text-[10px] uppercase font-bold text-slate-400 mb-1">${isSent ? '收件人' : '发件人'}</p><p class="text-sm font-semibold text-slate-700">${Utils.escapeHtml(phone)}</p></div>
              <div><p class="text-[10px] uppercase font-bold text-slate-400 mb-1">状态</p><p class="text-sm font-semibold">${isSent ? '已发送' : (msg.status || '--')}</p></div>
              <div><p class="text-[10px] uppercase font-bold text-slate-400 mb-1">编号</p><p class="text-sm font-semibold text-slate-700">#${msg.id || (msg._index !== undefined ? msg._index + 1 : '-')}</p></div>
              <div><p class="text-[10px] uppercase font-bold text-slate-400 mb-1">编码</p><p class="text-sm font-semibold text-slate-700">UCS-2 BigEndian</p></div>
              <div><p class="text-[10px] uppercase font-bold text-slate-400 mb-1">方向</p><p class="text-sm font-semibold text-blue-600">${isSent ? '发送 →' : '← 接收'}</p></div>
            </div>
          </div>`,
      });
    },

    confirmDelete(index, label) {
      App.confirm('确认删除', `确定要删除 #${index+1} (${label}) 这条短信吗？此操作不可撤销。`, async () => {
        try {
          await Api.deleteSms(index);
          App.success(`已删除 #${index+1}`);
          // 刷新列表
          const data = await Api.getSmsList();
          allMessages = (data.data?.messages || []).map((m, i) => ({ ...m, _index: i }));
          this.renderList();
          
          const btn = document.getElementById('btn-delete-all');
          if (btn) btn.classList.toggle('hidden', allMessages.length === 0);
        } catch (e) {
          App.error('删除失败: ' + e.message);
        }
      });
    },

    confirmDeleteAll() {
      App.confirm('⚠️ 危险操作', `确定要清空所有已读短信吗？这将删除模组中存储的全部${allMessages.length}条短信！`, async () => {
        try {
          await Api.deleteAllSms();
          App.success('已清空所有短信');
          allMessages = [];
          this.renderList();
          const btn = document.getElementById('btn-delete-all');
          if (btn) btn.classList.add('hidden');
        } catch (e) {
          App.error('清空失败: ' + e.message);
        }
      });
    },
  };

  window.MessagesPage = MessagesPage;
  App.registerPage('messages', render);
})();
