(function(){
  'use strict';

  function all(selector, root){
    return Array.prototype.slice.call((root || document).querySelectorAll(selector));
  }

  function escapeHtml(value){
    return String(value || '').replace(/[&<>"]/g, function(character){
      return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[character];
    });
  }

  function number(value, fallback){
    var parsed = parseFloat(value);
    return Number.isFinite(parsed) ? parsed : fallback;
  }

  function fixedFrameFor(image){
    var frame = image.parentElement;
    if(!frame) return null;
    frame.dataset.nyPhotoFrame = '1';
    var style = window.getComputedStyle(frame);
    if(style.position === 'static') frame.style.position = 'relative';
    frame.style.overflow = 'hidden';
    return frame;
  }

  function applyStoredPhotos(root){
    all('img[data-ny-photo]', root).forEach(function(image){
      if(image.dataset.nyActive !== '1') return;
      fixedFrameFor(image);
      var unit = image.dataset.nyUnit === 'pct' ? 'pct' : 'px';
      var limit = unit === 'pct' ? 5000 : 20000;
      var x = Math.max(-limit, Math.min(limit, number(image.dataset.nyX, 0)));
      var y = Math.max(-limit, Math.min(limit, number(image.dataset.nyY, 0)));
      var zoom = Math.max(0.35, Math.min(4, number(image.dataset.nyZoom, 1)));
      var fit = image.dataset.nyFit === 'cover' ? 'cover' : 'contain';
      var suffix = unit === 'pct' ? '%' : 'px';
      image.style.setProperty('--ny-photo-fit', fit);
      image.style.objectPosition = 'center center';
      image.style.transformOrigin = 'center center';
      if('translate' in image.style && 'scale' in image.style){
        image.style.transform = '';
        image.style.translate = x + suffix + ' ' + y + suffix;
        image.style.scale = String(zoom);
      }else{
        image.style.transform = 'translate(' + x + suffix + ',' + y + suffix + ') scale(' + zoom + ')';
      }
    });
  }

  function loadScript(source){
    if(!source || source.indexOf('{{') !== -1) return Promise.resolve();
    var cleanSource = source.split('#')[0];
    var existing = all('script[src]').find(function(script){
      return script.getAttribute('src') === cleanSource;
    });
    if(existing) return Promise.resolve();

    return new Promise(function(resolve){
      var script = document.createElement('script');
      script.src = cleanSource;
      script.defer = true;
      script.dataset.templateEffectSrc = cleanSource;
      script.onload = resolve;
      script.onerror = function(){
        console.warn('[NhaYen] Không tải được hiệu ứng:', cleanSource);
        resolve();
      };
      document.body.appendChild(script);
    });
  }

  function runTemplate(root){
    if(!root || root.dataset.invitationBooted === '1') return;
    if(window.NY_DESIGNER_PREVIEW){
      root.dataset.invitationBooted = '1';
      return;
    }
    var key = root.getAttribute('data-effect-key') || root.getAttribute('data-template');
    var source = root.getAttribute('data-effect-file') || '';
    loadScript(source).then(function(){
      var effect = window.RolaTemplateEffects && window.RolaTemplateEffects[key];
      if(typeof effect === 'function'){
        try{
          effect(root);
        }catch(error){
          console.error('[NhaYen] Hiệu ứng lỗi ở mẫu', key, error);
        }
      }
      root.dataset.invitationBooted = '1';
    });
  }

  function wishHtml(name, message, emoji){
    name = (name || '').trim();
    if(['khách','khach','khách mời','khach moi'].indexOf(name.toLowerCase()) !== -1) name = '';
    var nameHtml = name ? '<b>' + escapeHtml(name) + '</b>' : '';
    return "<div class='wish wish-pink-bar' style='--wish-delay:0ms'><span class='wish-emoji'>" +
      escapeHtml(emoji || '💖') + "</span><span class='wish-body'>" + nameHtml + '<small>' +
      escapeHtml(message || '') + '</small></span></div>';
  }

  // action="messages" trong HTML là đường dẫn TƯƠNG ĐỐI — trình duyệt tự
  // ghép với URL trang hiện tại bằng cách bỏ đoạn cuối cùng sau dấu "/". Ở
  // trang thiệp thật "/i/<slug>" (không có dấu / cuối), kết quả ghép ra
  // "/i/messages" (MẤT slug) chứ không phải "/i/<slug>/messages", nên lời
  // chúc luôn gửi vào sai địa chỉ và không bao giờ lưu được (404). Tự dựng
  // lại đúng URL từ chính path hiện tại, giống cách mẫu 01 đã làm
  // (xem publicSlugFromLocation trong mau01.js), thay vì tin vào form.action.
  function publicMessagesUrl(){
    var path = (window.location && window.location.pathname) || '';
    var match = path.match(/^\/i\/([^\/]+)/);
    return match ? '/i/' + encodeURIComponent(decodeURIComponent(match[1])) + '/messages' : '';
  }

  function bootWishForms(){
    all('[data-wish-form-public]').forEach(function(form){
      if(form.dataset.bound === '1') return;
      form.dataset.bound = '1';
      var box = form.closest('[data-public-wish-box]');
      var list = box && box.querySelector('.wish-list');
      var emojiInput = form.querySelector('[data-emoji-value]');
      var url = publicMessagesUrl();
      if(url) form.setAttribute('action', url);

      all('[data-emoji]', form).forEach(function(button){
        button.addEventListener('click', function(){
          all('[data-emoji]', form).forEach(function(item){ item.classList.remove('active'); });
          button.classList.add('active');
          if(emojiInput) emojiInput.value = button.dataset.emoji || '💖';
        });
      });

      form.addEventListener('submit', function(event){
        event.preventDefault();
        var data = new FormData(form);
        var name = String(data.get('name') || '').trim();
        var message = String(data.get('message') || '').trim();
        var emoji = String(data.get('emoji') || '💖');
        if(!message) return;

        if(!url){
          // Trang xem thử/thiết kế (không có slug thật) — chỉ hiện thử lên
          // danh sách tại chỗ, không có thiệp thật nào để lưu lời chúc vào.
          if(list){
            var emptyNode = list.querySelector('.wish-empty');
            if(emptyNode) emptyNode.remove();
            list.insertAdjacentHTML('afterbegin', wishHtml(name, message, emoji));
          }
          form.reset();
          if(emojiInput) emojiInput.value = emoji;
          return;
        }

        fetch(url, {method:'POST', body:new URLSearchParams(data)})
          .then(function(response){
            if(!response.ok) throw new Error('Không gửi được lời chúc');
            if(list){
              var empty = list.querySelector('.wish-empty');
              if(empty) empty.remove();
              list.insertAdjacentHTML('afterbegin', wishHtml(name, message, emoji));
            }
            form.reset();
            if(emojiInput) emojiInput.value = emoji;
          })
          .catch(function(){ form.submit(); });
      });
    });
  }

  function fitIntroNames(scope){
    all('.mau01-letter-names,.mau02-letter-names,.mau03-letter-names,.mau04-letter-names,.m05-letter-names', scope && scope.querySelectorAll ? scope : document).forEach(function(names){
      // Trước đây bỏ qua hẳn việc thu nhỏ khi đang ở trang thiệp thật (có
      // class ny-intro-responsive), vì tưởng --ny-intro-scale (thu nhỏ CẢ
      // khung intro theo bề rộng màn hình) là đủ. Nhưng đó là thu nhỏ ĐỀU cả
      // khối, không cứu được đúng dòng tên khi designer tự đặt cỡ chữ riêng
      // (tới 160px) lớn hơn hẳn phần còn lại — tên tràn ra ngoài khung 1180px
      // gốc rồi bị overflow:hidden của khung thư cắt mất một phần chữ. Phải
      // chạy luôn ở đây để tên dài/cỡ chữ lớn vẫn tự co vừa một dòng, không
      // bị khung cắt mất chữ.
      var container = names.parentElement;
      if(!container) return;
      names.style.setProperty('width', '100%', 'important');
      names.style.setProperty('max-width', 'none', 'important');
      names.style.setProperty('white-space', 'nowrap', 'important');
      names.style.setProperty('transform-origin', 'center center', 'important');
      // Chừa biên rộng hơn hẳn bề rộng "vừa khít" đo được (available chỉ
      // bằng 88% container, không phải 94%) — bản sao dùng để đo vẫn lệch
      // nhẹ (vài %) so với chữ thật đang hiển thị (khác ngữ cảnh kerning/
      // trạng thái tải font đúng lúc đo), tên cỡ chữ lớn (>100px) từng bị hụt
      // biên này nên vẫn tràn ra ngoài card dù đã tính co theo tỉ lệ.
      var available = Math.max(1, container.clientWidth * .88);
      var clone = names.cloneNode(true);
      clone.style.cssText = 'position:fixed!important;visibility:hidden!important;pointer-events:none!important;left:-99999px!important;top:0!important;width:max-content!important;max-width:none!important;white-space:nowrap!important;transform:none!important;translate:none!important;scale:1!important;animation:none!important;';
      // Gắn bản sao vào ĐÚNG container cha (trong cây .tpl-mau0X...), không
      // phải document.body — CSS cỡ chữ/font thư pháp của tên chỉ khớp theo
      // selector có tiền tố ".tpl-mau0X ..." (xem mau0X.css) và biến
      // --ny-name-font kế thừa từ .invitation; gắn ra ngoài body thì bản sao
      // rơi khỏi phạm vi đó, tự động lấy font/cỡ chữ mặc định của trang (nhỏ
      // hơn nhiều) — đo ra "natural" sai (nhỏ hơn thật), tưởng tên vừa 1 dòng
      // nên không thu nhỏ, trong khi tên thật vẫn tràn ra ngoài khung.
      container.appendChild(clone);
      var natural = Math.max(1, clone.getBoundingClientRect().width || clone.scrollWidth);
      clone.remove();
      var ratio = Math.max(.05, Math.min(1, available / natural));
      names.style.setProperty('scale', ratio.toFixed(5), 'important');
      names.dataset.nyIntroScale = ratio.toFixed(5);
    });
  }

  // Mẫu 01/02/05 hiện tên cô dâu chú rể ở bìa thư bằng hiệu ứng "wipe in"
  // dùng clip-path:inset(0 0 0 0) làm trạng thái ĐÃ HIỆN XONG (chạy transition
  // từ inset(0 100% 0 0) sang đây). Vấn đề: inset(0 0 0 0) vẫn là một PHÉP
  // CẮT đúng khít theo kích thước GỐC (chưa scale) của khối chữ — khác hẳn
  // "không cắt gì cả". Tên bình thường vừa khít khối nên không thấy khác gì,
  // nhưng hễ cỡ chữ được chỉnh to hơn hẳn (qua "Cỡ tên" hoặc cỡ chữ riêng
  // từng ô, tới 160px) khiến chữ tự nhiên rộng hơn khối chứa, phần thừa bị
  // clip-path này cắt mất luôn — bất kể overflow:visible đã set ở CSS khác,
  // vì clip-path là một cơ chế cắt HOÀN TOÀN riêng, không liên quan overflow.
  // Sau khi hiệu ứng wipe-in chạy xong (1.4s), bỏ hẳn clip-path để chữ to
  // không còn bị cắt mất một phần — không đụng vào lúc đang chạy để hiệu ứng
  // xuất hiện dần vẫn mượt như cũ.
  function releaseIntroNameClip(){
    all('.mau01-letter-names,.mau02-letter-names,.mau03-letter-names,.mau04-letter-names,.m05-letter-names').forEach(function(names){
      names.style.setProperty('clip-path', 'none', 'important');
    });
  }

  var musicControllers = [];
  function bindMusic(root, button){
    if(!root || !button || button.dataset.nyMusicBound === '1') return root && root.__nyMusicController;
    button.dataset.nyMusicBound = '1';
    var src = String(button.getAttribute('data-audio-src') || '').trim();
    if(!src || src.indexOf('{{') !== -1){
      button.title = 'Chưa upload nhạc';
      return null;
    }
    var audio = new Audio();
    audio.src = src;
    audio.loop = true;
    audio.preload = 'auto';
    audio.volume = .82;
    var controller = {root:root, button:button, audio:audio};
    root.__nyMusicController = controller;
    musicControllers.push(controller);

    function sync(){
      var playing = !audio.paused && !audio.ended;
      button.classList.toggle('playing', playing);
      button.setAttribute('aria-label', playing ? 'Tắt nhạc' : 'Bật nhạc');
    }
    function play(){
      musicControllers.forEach(function(item){
        if(item !== controller && !item.audio.paused){ item.audio.pause(); item.button.classList.remove('playing'); }
      });
      var promise = audio.play();
      if(promise && promise.then) promise.then(sync).catch(function(){ sync(); });
      else sync();
    }
    function toggle(event){
      if(event){ event.preventDefault(); event.stopPropagation(); }
      if(audio.paused) play(); else { audio.pause(); sync(); }
    }
    button.addEventListener('click', toggle);
    audio.addEventListener('play', sync);
    audio.addEventListener('pause', sync);

    var openButton = root.querySelector('[data-letter-open]');
    if(openButton){
      openButton.addEventListener('click', function(){
        // This listener runs from the user's trusted click, so browsers allow audio.
        if(audio.paused) play();
      }, true);
    }
    return controller;
  }

  window.NhaYenMusicController = {bind:bindMusic};
  window.NhaYenFitIntroNames = fitIntroNames;

  function boot(){
    all('.invitation[data-template]').forEach(function(root){
      applyStoredPhotos(root);
      var musicButton = root.querySelector('[data-audio-src]');
      if(musicButton) bindMusic(root, musicButton);
      runTemplate(root);
    });
    bootWishForms();
    fitIntroNames();
    if(document.fonts && document.fonts.ready){
      document.fonts.ready.then(fitIntroNames).catch(function(){});
    }
    setTimeout(fitIntroNames, 800);
    setTimeout(function(){ releaseIntroNameClip(); fitIntroNames(); }, 1600);
  }

  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot, {once:true});
  else boot();

  window.addEventListener('resize', fitIntroNames);
  window.NhaYenBootInvitation = boot;
})();
