/* Z-PicEditor — host bridge and everyday quick actions on top of miniPaint */
(function () {
	'use strict';

	var TARGETS = {
		open: 'file/open.open_file',
		resize: 'image/resize.resize',
		rotate_left: 'image/rotate.left',
		rotate_right: 'image/rotate.right',
		flip_h: 'image/flip.horizontal',
		flip_v: 'image/flip.vertical',
		levels: 'image/adjust.levels',
		vibrance: 'image/vibrance.vibrance'
	};

	var ACTION_LABELS = {
		open: '打开图片',
		resize: '调整大小对话框',
		rotate_left: '向左旋转 90 度',
		rotate_right: '向右旋转 90 度',
		flip_h: '水平翻转',
		flip_v: '垂直翻转',
		levels: '色阶',
		vibrance: '自然饱和度'
	};

	var params = new URLSearchParams(window.location.search);
	var hostMode = params.get('zhost') === '1' || params.get('host') === '1';
	var toastTimer = null;
	var initialized = false;

	function createElement(tag, className, text) {
		var el = document.createElement(tag);
		if (className) el.className = className;
		if (text != null) el.textContent = text;
		return el;
	}

	function toast(message, isError) {
		var el = document.getElementById('zpe-toast');
		if (!el) {
			el = createElement('div', 'zpe-toast');
			el.id = 'zpe-toast';
			document.body.appendChild(el);
		}
		el.textContent = message;
		el.classList.toggle('error', !!isError);
		el.classList.add('show');
		window.clearTimeout(toastTimer);
		toastTimer = window.setTimeout(function () {
			el.classList.remove('show');
		}, 2600);
	}

	function action(name) {
		var target = TARGETS[name];
		if (!target) {
			toast('未知操作：' + name, true);
			return false;
		}
		if (!window.ZApp || !window.ZApp.GUI || !window.ZApp.GUI.GUI_menu) {
			toast('编辑器尚未就绪，请稍候重试', true);
			return false;
		}
		window.ZApp.GUI.GUI_menu.close_menu();
		window.ZApp.GUI.GUI_menu.emit('select_target', target, { target: target });
		return true;
	}

	function fileNameWithoutExtension(name) {
		return String(name || 'image').replace(/\.[^.]+$/, '');
	}

	function buildExportName(type) {
		var ext = String(type || 'PNG').toLowerCase();
		if (ext === 'jpeg') ext = 'jpg';
		var current = '';
		try {
			current = (window.ZApp && window.ZApp.DocumentFile && window.ZApp.DocumentFile.get_current_name)
				? window.ZApp.DocumentFile.get_current_name()
				: '';
		} catch (e) { current = ''; }
		return fileNameWithoutExtension(current || 'z-picedit-export') + '.' + ext;
	}

	function downloadBlob(blob, name) {
		var url = URL.createObjectURL(blob);
		var a = document.createElement('a');
		a.href = url;
		a.download = name;
		a.style.display = 'none';
		document.body.appendChild(a);
		a.click();
		window.setTimeout(function () {
			URL.revokeObjectURL(url);
			a.remove();
		}, 1500);
	}

	async function exportBlob(type, quality) {
		if (!window.miniPaint || !window.miniPaint.export) {
			throw new Error('miniPaint export API 尚未就绪');
		}
		return window.miniPaint.export({
			type: type || 'PNG',
			quality: typeof quality === 'number' ? quality : 92
		});
	}

	async function exportDataURL(type, quality) {
		var blob = await exportBlob(type, quality);
		return await new Promise(function (resolve, reject) {
			var reader = new FileReader();
			reader.onload = function () { resolve(reader.result); };
			reader.onerror = function () { reject(reader.error); };
			reader.readAsDataURL(blob);
		});
	}

	async function finish() {
		var btn = document.getElementById('zpe-finish');
		var format = document.getElementById('zpe-format');
		var type = format ? format.value : 'PNG';
		if (btn) btn.disabled = true;
		try {
			var blob = await exportBlob(type, 92);
			var name = buildExportName(type);
			if (window.parent && window.parent !== window) {
				window.parent.postMessage({
					type: 'z-picedit:result',
					fileName: name,
					mime: blob.type,
					blob: blob
				}, '*');
				toast('已导出并发送回宿主：' + name);
			} else {
				downloadBlob(blob, name);
				toast('已保存：' + name);
			}
			window.dispatchEvent(new CustomEvent('z-picedit-finish', {
				detail: { fileName: name, mime: blob.type, size: blob.size }
			}));
			return { fileName: name, mime: blob.type, size: blob.size, blob: blob };
		} catch (err) {
			console.error('[Z-PicEditor] export failed:', err);
			toast('导出失败：' + (err && err.message ? err.message : err), true);
			throw err;
		} finally {
			if (btn) btn.disabled = false;
		}
	}

	function injectBar() {
		if (initialized) return;
		var submenu = document.querySelector('.submenu');
		if (!submenu) return;
		initialized = true;

		var brand = createElement('div', 'zpe-brand');
		brand.appendChild(createElement('span', 'zpe-brand-mark', 'Z'));
		var brandText = createElement('span', 'zpe-brand-name');
		brandText.innerHTML = 'Z-PicEditor<small>日常图片编辑 · 本地运行</small>';
		brand.appendChild(brandText);

		var quick = createElement('div', 'zpe-quickbar');
		quick.id = 'zpe-quickbar';
		var quickButtons = [
			['open', '打开图片', 'zpe-btn zpe-btn-accent', '打开本地图片'],
			['resize', '调整大小', 'zpe-btn', '调整图片尺寸与缩放方式'],
			['rotate_left', '↶ 左转', 'zpe-btn', '向左旋转 90°'],
			['rotate_right', '↷ 右转', 'zpe-btn', '向右旋转 90°'],
			['flip_h', '⇄ 水平翻转', 'zpe-btn', '水平翻转'],
			['flip_v', '⇅ 垂直翻转', 'zpe-btn', '垂直翻转'],
			['levels', '色阶', 'zpe-btn', '调整色阶'],
			['vibrance', '自然饱和度', 'zpe-btn', '调整自然饱和度']
		];
		quickButtons.forEach(function (def) {
			var b = createElement('button', def[2], def[1]);
			b.type = 'button';
			b.title = def[3];
			b.dataset.zpeAction = def[0];
			b.addEventListener('click', function () { action(def[0]); });
			quick.appendChild(b);
		});

		var exportBar = createElement('div', 'zpe-exportbar');
		var format = createElement('select', 'zpe-format');
		format.id = 'zpe-format';
		format.title = '导出格式';
		[['PNG', 'PNG'], ['JPG', 'JPG'], ['WEBP', 'WEBP']].forEach(function (opt) {
			var o = document.createElement('option');
			o.value = opt[0];
			o.textContent = opt[1];
			format.appendChild(o);
		});
		exportBar.appendChild(format);

		var finishBtn = createElement('button', 'zpe-finish', window.parent !== window ? '完成并返回' : '完成并保存');
		finishBtn.id = 'zpe-finish';
		finishBtn.type = 'button';
		finishBtn.title = '保存当前编辑结果（Ctrl+S / Ctrl+Shift+E）';
		finishBtn.addEventListener('click', function () {
			finish().catch(function () {});
		});
		exportBar.appendChild(finishBtn);

		submenu.insertBefore(exportBar, submenu.firstChild);
		submenu.insertBefore(quick, submenu.firstChild);
		submenu.insertBefore(brand, submenu.firstChild);

		// Keep attributes visible when the current tool has parameters
		window.addEventListener('keydown', function (e) {
			if (!(e.ctrlKey || e.metaKey)) return;
			var key = String(e.key || '').toLowerCase();
			var standaloneSave = window.parent === window && !e.shiftKey && key === 's';
			var quickExport = e.shiftKey && key === 'e';
			if (standaloneSave || quickExport) {
				e.preventDefault();
				e.stopImmediatePropagation();
				finish().catch(function () {});
			}
		}, true);
	}

	function brandTitle() {
		if (document.title && document.title.indexOf('miniPaint') !== -1) {
			document.title = document.title.replace(/miniPaint/g, 'Z-PicEditor');
		}
	}

	function init() {
		injectBar();
		brandTitle();
		new MutationObserver(brandTitle).observe(document.querySelector('title'), { childList: true, characterData: true, subtree: true });
		if (params.get('open') === '1' && window.miniPaint && window.miniPaint.open) {
			window.miniPaint.open('/__zopen__/current').catch(function (err) {
				console.error('[Z-PicEditor] auto open failed:', err);
				toast('打开指定图片失败', true);
			});
		}
	}

	window.ZPicEditor = {
		version: '0.1.0',
		actions: TARGETS,
		action: action,
		exportBlob: exportBlob,
		exportDataURL: exportDataURL,
		finish: finish,
		toast: toast,
		isHostMode: hostMode
	};

	if (window.miniPaint && window.miniPaint.ready) {
		window.miniPaint.ready.then(init);
	} else {
		window.addEventListener('load', init);
	}
})();
