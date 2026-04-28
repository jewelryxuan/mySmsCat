/**
 * SMS Cat Web - 批量发送页面
 */
(function() {
  'use strict';

  async function render(container) {
    container.innerHTML = `
      <div class="max-w-5xl mx-auto">
        <!-- 头部 -->
        <div class="flex justify-between items-end mb-6">
          <div>
            <h2 class="font-h2">批量发送</h2>
            <p class="font-body-sm text-slate-500 mt-1">上传文件或手动输入批量发送短信</p>
          </div>
        </div>

        <!-- 配置区 -->
        <div class="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-4">
          <!-- 输入区 -->
          <div class="lg:col-span-2 bg-white rounded-xl border border-slate-200 shadow-[0_2px_8px_rgba(0,0,0,0.06)] p-padding-card">
            <div class="flex items-center gap-2 mb-3"><span class="material-symbols-outlined text-primary">keyboard</span><h3 class="font-h3">手动输入</h3></div>
            <p class="text-body-sm text-slate-400 mb-3 text-xs">格式：每行一条，手机号和内容用逗号分隔</p>
            <textarea id="batch-input" rows="8" placeholder="13800138000,您好，这是第一条测试消息&#10;13900139000,这是第二条消息，支持中文"
              class="w-full bg-surface-container-low border border-outline-variant rounded-xl p-4 font-mono text-sm outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all resize-none"></textarea>
            <div class="flex items-center justify-between mt-2">
              <span id="batch-count" class="text-xs text-slate-400">0 条待发送</span>
              <button onclick="BatchPage.parseInput()" class="px-4 py-1.5 bg-slate-100 hover:bg-slate-200 rounded-lg text-xs font-medium transition-colors">解析预览</button>
            </div>
          </div>

          <!-- 配置面板 -->
          <div class="bg-white rounded-xl border border-slate-200 shadow-[0_2px_8px_rgba(0,0,0,0.06)] p-padding-card flex flex-col justify-between">
            <div>
              <div class="flex items-center gap-2 mb-4"><span class="material-symbols-outlined text-primary">tune</span><h3 class="font-h3">配置</h3></div>
              <div class="space-y-4">
                <div>
                  <label class="text-label-sm text-on-surface-variant uppercase mb-1 block text-xs">发送间隔</label>
                  <select id="batch-interval" class="w-full bg-white border border-outline-variant rounded-lg px-3 py-2 text-sm outline-none focus:border-primary">
                    <option value="0">立即发送（无间隔）</option>
                    <option value="1000" selected>1秒/条</option>
                    <option value="2000">2秒/条</option>
                    <option value="3000">3秒/条</option>
                    <option value="5000">5秒/条</option>
                  </select>
                </div>
                <div>
                  <label class="text-label-sm text-on-surface-variant uppercase mb-1 block text-xs">失败重试</label>
                  <select id="batch-retry" class="w-full bg-white border border-outline-variant rounded-lg px-3 py-2 text-sm outline-none focus:border-primary">
                    <option value="0">不重试</option>
                    <option value="1" selected>重试1次</option>
                    <option value="2">重试2次</option>
                  </select>
                </div>
              </div>
            </div>
            
            <!-- 统计 & 发送按钮 -->
            <div class="pt-5 border-t border-slate-200 mt-4 space-y-3">
              <div class="flex justify-between text-xs">
                <span class="text-slate-500">预计总数:</span>
                <span id="batch-total" class="font-bold text-slate-700">0 条</span>
              </div>
              <button onclick="BatchPage.startSend()" id="batch-send-btn"
                class="w-full py-3.5 bg-primary text-on-primary font-bold rounded-lg shadow-lg hover:bg-primary-container active:translate-y-[1px] transition-all flex items-center justify-center gap-2">
                <span class="material-symbols-outlined">rocket_launch</span> 开始发送
              </button>
            </div>
          </div>
        </div>

        <!-- 预览表格 -->
        <div id="batch-preview-section" class="hidden">
          <div class="bg-white rounded-xl border border-slate-200 shadow-[0_2px_8px_rgba(0,0,0,0.06)] overflow-hidden mb-4">
            <div class="p-padding-card border-b border-slate-200 flex items-center justify-between">
              <span class="font-label font-bold flex items-center gap-2"><span class="material-symbols-outlined text-primary">fact_check</span>发送队列</span>
              <span id="preview-badge" class="text-xs"></span>
            </div>
            <div class="overflow-x-auto max-h-64 overflow-y-auto">
              <table class="w-full text-left border-collapse text-sm">
                <thead class="bg-slate-50 sticky top-0">
                  <tr>
                    <th class="px-5 py-3 text-label-sm text-slate-500 font-semibold">#</th>
                    <th class="px-5 py-3 text-label-sm text-slate-500 font-semibold">手机号</th>
                    <th class="px-5 py-3 text-label-sm text-slate-500 font-semibold">内容预览</th>
                    <th class="px-5 py-3 text-label-sm text-slate-500 font-semibold w-20">字数</th>
                    <th class="px-5 py-3 text-label-sm text-slate-500 font-semibold w-20">状态</th>
                  </tr>
                </thead>
                <tbody id="batch-table-body" class="divide-y divide-slate-100"></tbody>
              </table>
            </div>
          </div>
        </div>

        <!-- 结果统计 -->
        <div id="batch-result-section" class="hidden">
          <div class="bg-white rounded-xl border border-slate-200 shadow-[0_2px_8px_rgba(0,0,0,0.06)] p-padding-card">
            <div class="p-padding-card border-b border-slate-200 flex items-center justify-between">
              <span class="font-label font-bold flex items-center gap-2"><span class="material-symbols-outlined text-primary">summarize</span>发送结果</span>
            </div>
            <div id="batch-results" class="overflow-x-auto max-h-80 overflow-y-auto"></div>
          </div>
        </div>
      </div>
    `;

    BatchPage.bindEvents();
  }

  const BatchPage = {
    queue: [],
    isSending: false,
    results: [],

    bindEvents() {
      const input = document.getElementById('batch-input');
      if (input) {
        input.addEventListener('input', Utils.debounce(() => {
          const lines = input.value.trim().split('\n').filter(l => l.trim());
          const count = this.countValid(lines);
          document.getElementById('batch-count').textContent = `${count} 条有效`;
          document.getElementById('batch-total').textContent = `${count} 条`;
        }, 200));
      }
    },

    countValid(lines) {
      return lines.filter(l => {
        const parts = l.split(/[,，]/);
        const phone = (parts[0] || '').replace(/\D/g, '');
        return phone && /^1\d{10}$/.test(phone);
      }).length;
    },

    parseInput() {
      const input = document.getElementById('batch-input');
      if (!input) return;
      
      const raw = input.value;
      if (!raw.trim()) { App.warn('请先输入数据'); return; }

      const lines = raw.trim().split('\n').filter(l => l.trim());
      this.queue = [];
      let skipped = 0;

      for (const line of lines) {
        const idx = line.indexOf(',');
        const cnIdx = line.indexOf('，');
        const sep = (cnIdx >= 0 && (idx < 0 || cnIdx < idx)) ? cnIdx : idx;
        
        let phone = '', content = '';
        if (sep > 0) {
          phone = line.slice(0, sep).trim().replace(/\D/g, '');
          content = line.slice(sep + 1).trim();
        } else {
          phone = line.replace(/\D/g, '');
        }

        if (!/^1\d{10}$/.test(phone)) { skipped++; continue; }
        
        const stats = Utils.smsStats(content);
        this.queue.push({ phone, content, stats, status: 'pending' });
      }

      if (this.queue.length === 0) {
        App.error(`没有找到有效的手机号（跳过${skipped}行）`);
        return;
      }

      // 显示预览
      this.renderPreview();
      App.success(`解析成功: ${this.queue.length} 条有效` + (skipped ? `, 跳过 ${skipped} 行无效数据` : ''));
    },

    renderPreview() {
      const section = document.getElementById('batch-preview-section');
      const tbody = document.getElementById('batch-table-body');
      const badge = document.getElementById('preview-badge');
      if (!section || !tbody) return;

      section.classList.remove('hidden');
      badge.innerHTML = `<span class="flex items-center gap-1 px-2.5 py-1 bg-primary-container/10 text-primary text-label-sm rounded-full"><span class="w-2 h-2 rounded-full bg-primary"></span>${this.queue.length} 条待发</span>`;

      tbody.innerHTML = this.queue.map((item, i) => `
        <tr class="hover:bg-slate-50/80 transition-colors ${i % 2 === 0 ? 'bg-white' : 'bg-white'}">
          <td class="px-5 py-3 text-slate-400">${i + 1}</td>
          <td class="px-5 py-3 font-mono font-medium text-slate-800">${Utils.maskPhone(item.phone)}</td>
          <td class="px-5 py-3 text-slate-500 text-xs max-w-xs truncate">${Utils.escapeHtml(item.content.slice(0, 40))}${item.content.length > 40 ? '...' : ''}</td>
          <td class="px-5 py-3 text-xs ${item.stats.totalChars > item.stats.limit ? 'text-error font-bold' : 'text-slate-600'}">${item.stats.totalChars}/${item.stats.limit}</td>
          <td class="px-5 py-3"><span class="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-100 text-slate-500">等待</span></td>
        </tr>`).join('');

      document.getElementById('batch-total').textContent = `${this.queue.length} 条`;
    },

    async startSend() {
      if (this.isSending) return;
      if (this.queue.length === 0) { App.warn('队列为空'); return; }

      // 检查超长
      const overlong = this.queue.filter(q => q.stats.totalChars > q.stats.limit);
      if (overlong.length > 0) {
        App.confirm('存在超长内容', `${overlong.length}条消息超过字数限制，可能发送失败。是否继续？`, () => {
          this.doSend();
        });
        return;
      }

      this.doSend();
    },

    async doSend() {
      this.isSending = true;
      this.results = [];

      const btn = document.getElementById('batch-send-btn');
      btn.disabled = true;
      btn.innerHTML = '<span class="spinner mr-2"></span>发送中...';
      btn.className = btn.className.replace('bg-primary', 'bg-yellow-500');

      const interval = parseInt(document.getElementById('batch-interval')?.value || '1000');
      const retry = parseInt(document.getElementById('batch-retry')?.value || '0');

      const resultSection = document.getElementById('batch-result-section');
      const resultsEl = document.getElementById('batch-results');

      let success = 0, fail = 0;

      for (let i = 0; i < this.queue.length; i++) {
        const item = this.queue[i];
        item.status = 'sending';
        this.updateRow(i);

        try {
          await Api.sendSms(item.phone, item.content);
          item.status = 'success';
          success++;
          this.results.push({ ...item, detail: 'OK' });
        } catch (e) {
          // 重试逻辑
          let retried = false;
          for (let r = 0; r < retry && !retried; r++) {
            await new Promise(r => setTimeout(r, 1500));
            try {
              await Api.sendSms(item.phone, item.content);
              item.status = 'success';
              success++;
              retried = true;
              this.results.push({ ...item, detail: `第${r+1}次重试成功` });
              break;
            } catch (retryErr) { /* continue */ }
          }

          if (!retried) {
            item.status = 'fail';
            fail++;
            this.results.push({ ...item, detail: e.message });
          }
        }

        this.updateRow(i);
        this.renderResults(success, fail);
        
        // 间隔
        if (i < this.queue.length - 1) {
          await new Promise(r => setTimeout(r, interval));
        }
      }

      // 完成
      btn.disabled = false;
      btn.innerHTML = '<span class="material-symbols-outlined">rocket_launch</span> 开始发送';
      btn.className = 'bg-primary text-on-primary font-bold rounded-lg shadow-lg hover:bg-primary-container active:translate-y-[1px] transition-all flex items-center justify-center gap-2';
      this.isSending = false;

      App.success(`发送完成! 成功 ${success} / 失败 ${fail}`);
    },

    updateRow(idx) {
      const rows = document.querySelectorAll('#batch-table-body tr');
      if (!rows[idx]) return;
      
      const td = rows[idx].querySelector('td:last-child');
      if (!td) return;

      const item = this.queue[idx];
      const map = {
        pending: '<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-100 text-slate-500">等待</span>',
        sending: '<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-blue-50 text-primary animate-pulse">发送中</span>',
        success: '<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-secondary-container/20 text-secondary flex items-center gap-0.5"><span class="material-symbols-outlined text-[12px]">check_circle</span>成功</span>',
        fail: '<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-error-container/10 text-error flex items-center gap-0.5"><span class="material-symbols-outlined text-[12px]">error</span>失败</span>',
      };
      td.innerHTML = map[item.status] || map.pending;
    },

    renderResults(succ, fail) {
      const section = document.getElementById('batch-result-section');
      const el = document.getElementById('batch-results');
      if (!section || !el) return;
      section.classList.remove('hidden');

      el.innerHTML = `
        <div class="p-4 bg-slate-50 flex items-center gap-4 mb-3 rounded-t-lg">
          <span class="flex items-center gap-1.5 px-3 py-1 bg-secondary-container/20 text-secondary text-sm rounded-full font-bold">
            <span class="w-2 h-2 rounded-full bg-secondary"></span>${succ} 成功
          </span>
          ${fail > 0 ? `<span class="flex items-center gap-1.5 px-3 py-1 bg-error-container/10 text-error text-sm rounded-full font-bold"><span class="w-2 h-2 rounded-full bg-error"></span>${fail} 失败</span>` : ''}
          <span class="text-xs text-slate-400 ml-auto">${succ + fail} / ${this.queue.length}</span>
        </div>
        <table class="w-full text-left border-collapse text-sm">
          <thead class="bg-slate-50"><tr>
            <th class="px-4 py-2.5 text-xs font-bold text-slate-500">#</th>
            <th class="px-4 py-2.5 text-xs font-bold text-slate-500">手机号</th>
            <th class="px-4 py-2.5 text-xs font-bold text-slate-500">状态</th>
            <th class="px-4 py-2.5 text-xs font-bold text-slate-500">详情</th>
          </tr></thead>
          <tbody>${this.results.map((r, i) => `
            <tr class="${r.status === 'fail' ? 'bg-red-50/30' : ''}">
              <td class="px-4 py-2.5 text-slate-400">${i + 1}</td>
              <td class="px-4 py-2.5 font-mono font-medium">${Utils.maskPhone(r.phone)}</td>
              <td class="px-4 py-2.5">${r.status === 'success' 
                ? '<span class="inline-flex items-center gap-1 text-secondary"><span class="material-symbols-outlined text-sm">check_circle</span>成功</span>'
                : '<span class="inline-flex items-center gap-1 text-error"><span class="material-symbols-outlined text-sm">error</span>失败</span>'}
              </td>
              <td class="px-4 py-2.5 text-slate-500 text-xs">${Utils.escapeHtml(r.detail || '-')}</td>
            </tr>`).join('')}</tbody>
        </table>`;
    },
  };

  window.BatchPage = BatchPage;
  App.registerPage('batch', render);
})();
