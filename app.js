const categories = [["全部","✦"],["家具家居","🪑"],["数码电器","🎧"],["教材书籍","📚"],["自行车","🚲"],["厨房用品","🍳"],["美妆穿搭","🧥"],["其他","📦"]];
const cities = ["伦敦","曼彻斯特","利兹","爱丁堡","伯明翰","格拉斯哥","布里斯托","谢菲尔德","诺丁汉","利物浦","纽卡斯尔","牛津","剑桥","南安普顿","埃克塞特","约克","考文垂","卡迪夫","贝尔法斯特"];
const state = { user: null, products: [], category: "全部", sort: "recommended", activeConversation: null, activeProduct: null, publicProfileId: null, messageTimer: null, imageData: null, detailImageData: [], avatarData: null, profileEditing: false, schoolVerificationEmail: null, passwordResetEmail: null, loginCooldownTimer: null };
const $ = selector => document.querySelector(selector);
const $$ = selector => [...document.querySelectorAll(selector)];
const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, character => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#039;"}[character]));

const translations = {
  "搜索":"Search","搜索宜家家具、自行车、教材…":"Search furniture, bikes, textbooks…","消息":"Messages","登录 / 注册":"Log in / Sign up","发布闲置":"Post item","＋ 发布闲置":"+ Post item",
  "专为英国留学生打造":"Made for international students in the UK","让闲置继续":"Give pre-loved items","在英国生活":"another life in the UK",
  "同校认证、附近面交、毕业轻松清仓。":"Verified students, local meetups, easy graduation clear-outs.","买得放心，卖得省心。":"Buy with confidence, sell with ease.",
  "立即发布闲置":"Post an item","随便逛逛 →":"Start browsing →","在售好物":"active listings","英国大学":"UK universities","平均省下":"average saved",
  "通勤自行车":"Commuter bike","宜家落地灯":"IKEA floor lamp","商科教材":"Business textbook","附近面交":"Local meetup","更轻松":"made easier",
  "大学邮箱认证":"University email verification","更真实的校园交易":"A more trusted campus marketplace","站内发现与沟通":"Discover and chat on Jibao",
  "确认意愿后自行交换联系方式":"Exchange contact details after agreeing","让好物再循环":"Keep good items in circulation","搬家毕业不浪费":"Move or graduate with less waste",
  "发现附近好物":"Discover nearby finds","今天想淘点什么？":"What are you looking for today?","全英国":"All UK",
  "猜你喜欢":"For you","最新发布":"Newest","大家在看":"Popular","综合":"Recommended","价格最低":"Lowest price",
  "正在从数据库加载好物…":"Loading listings from the database…","数据服务暂时不可用":"The data service is temporarily unavailable",
  "暂时没找到合适的闲置":"No matching listings yet","换个关键词或城市试试看":"Try another keyword or city",
  "毕业不留遗憾，也不留闲置":"Graduate with memories, not clutter","毕业季清仓专区":"Graduation clear-out","逛逛毕业好物 →":"Browse graduation finds →",
  "让每一次搬家，都轻一点。":"Make every move a little lighter.","安全交易指南":"Safety guide","联系我们":"Contact us","用户协议":"Terms",
  "一分钟发布 · 数据将永久保存":"Post in one minute · Stored securely","把闲置交给下一位同学":"Pass it on to another student",
  "宝贝首页主图":"Main listing image","必填 · 仅 1 张":"Required · 1 image","＋ 选择首页主图":"+ Choose main image",
  "用于商品首页卡片，支持 JPG、PNG、WebP，最大 5MB":"Shown on listing cards. JPG, PNG or WebP, max 5MB",
  "照片图库":"Photo library","从手机相册选择":"Choose from your phone","直接拍照":"Take photo","打开后置摄像头":"Open rear camera",
  "宝贝细节图":"Detail images","选填 · 最多 6 张":"Optional · Up to 6","＋ 选择细节图":"+ Choose detail images",
  "展示更多角度、瑕疵与配件；每张最大 5MB":"Show more angles, flaws and accessories; max 5MB each","可一次选择多张":"Choose multiple images","每次追加一张":"Add one at a time",
  "商品名称":"Item name","例如：宜家落地灯":"e.g. IKEA floor lamp","售价 (£)":"Price (£)","原价 (£)":"Original price (£)","选填":"Optional","例如 25":"e.g. 25",
  "发布类型":"Listing type","普通出售":"Standard sale","预售":"Presale","现在就可以交易":"Ready to trade now","先挂出来试需求":"List first and test demand",
  "预售设置":"Presale settings","是否需要定金":"Deposit required?","不需要定金":"No deposit","需要定金":"Deposit required","先沟通确认":"Confirm in chat first","买家需要先付定金":"Buyer pays a deposit first","定金金额 (£)":"Deposit amount (£)","例如 5":"e.g. 5",
  "所在城市":"City","分类":"Category","成色":"Condition","交易方式":"Handover method","面交":"Meetup","快递":"Delivery","都可以":"Either",
  "与对方约定地点当面交付":"Arrange an in-person handover","沟通后由卖家安排寄送":"Seller arranges delivery after chatting","面交或快递均可协商":"Meetup or delivery can be discussed",
  "描述":"Description","说说成色、交易细节和出售原因…":"Describe condition, handover details and why you are selling…","发布商品":"Publish listing",
  "交易沟通":"Marketplace chat","选择一个对话":"Choose a conversation","和卖家确认成色、价格与交易方式":"Confirm condition, price and handover method with the seller",
  "欢迎来到 Jibao":"Welcome to Jibao","加入真实、友好的英国留学生二手社区":"Join a friendly, trusted marketplace for students in the UK",
  "登录":"Log in","注册":"Sign up","邮箱":"Email","密码":"Password","至少 8 个字符":"At least 8 characters","登录 Jibao":"Log in to Jibao",
  "演示账户：rui@ucl.ac.uk / demo1234":"Demo account: rui@ucl.ac.uk / demo1234","昵称":"Display name","常用城市":"Home city","设置密码":"Create password",
  "支持任何有效邮箱":"Any valid email address","至少 10 位，同时包含字母和数字":"At least 10 characters with letters and numbers",
  "至少 10 位":"At least 10 characters","包含字母":"Contains a letter","包含数字":"Contains a number","不含空格":"No spaces",
  "再次输入密码":"Confirm password","再次输入相同密码":"Enter the same password again","请再次输入密码进行确认":"Enter your password again to confirm","创建账户":"Create account",
  "首页":"Home","发现":"Discover","我的":"Me","访":"G","收藏":"Favourite","为你推荐":"For you","面交 / 快递":"Meetup / Delivery","选择城市":"Choose city","Jibao 首页":"Jibao home",
  "近全新":"Like new","九成新":"Excellent","八成新":"Good","正常使用痕迹":"Used condition",
  "浏览":"Views","回复率":"Reply rate","查看主页与信用评价 →":"View profile and reviews →","Jibao 不处理付款":"Jibao does not process payments",
  "该商品已售出":"This item has been sold","这是你发布的商品":"This is your listing","聊聊卖家":"Chat with seller",
  "现货":"Ready now","预售商品":"Presale listing","无需定金":"No deposit","需定金":"Deposit required","先收集购买意向，具体交付时间与定金请和卖家确认。":"This listing is collecting interest first. Confirm timing and deposit with the seller.",
  "公开讨论":"Public discussion","大家都在聊":"Community comments","加载中…":"Loading…","发表评论":"Post comment","登录后参与讨论":"Log in to comment",
  "问问成色、尺寸，或者分享你的看法…":"Ask about condition or size, or share your thoughts…","还没有评论，来做第一个发言的人吧。":"No comments yet. Start the conversation.",
  "未认证学校":"University not verified","我的闲置":"My listings","我的收藏":"My favourites","在售中":"Active","已售出":"Sold","已清除":"Cleared",
  "查看":"View","标记已售出":"Mark as sold","恢复在售":"Restore listing","清除":"Clear","编辑资料":"Edit profile","退出登录":"Log out",
  "粉丝":"Followers","关注":"Following","信用评价":"Reviews","大学邮箱认证":"University email verification","保存":"Save","取消":"Cancel",
  "个人中心":"Account","账户概览":"Overview","资料与认证":"Profile & verification","管理你的闲置、收藏与个人身份资料":"Manage your listings, favourites and account details",
  "返回逛逛":"Back to marketplace","发布新闲置":"Post new listing","闲置管理":"Manage listings","全部闲置":"All listings","收藏夹":"Favourites",
  "个人资料":"Profile details","账户设置":"Account settings","查看全部":"View all","暂时没有闲置":"No listings yet","暂时没有收藏":"No favourites yet",
  "开始发布":"Create a listing","去市场逛逛":"Browse marketplace","基本资料":"Basic information","学校认证":"University verification","已完成认证":"Verified",
  "管理在售与已售出商品 →":"Manage active and sold listings →","查看保存的好物 →":"View saved finds →","及时回复更容易成交":"Fast replies help you make deals",
  "最近发布":"Recent listings","最近收藏":"Recent favourites","管理商品状态":"Manage listing status","保存喜欢的好物":"Saved finds",
  "忘记密码？":"Forgot password?","反馈建议":"Feedback","帮助 Jibao 变得更好":"Help improve Jibao","告诉我们你的想法":"Share your thoughts",
  "功能建议、使用问题和安全隐患都可以在这里告诉我们。":"Tell us about feature ideas, problems or safety concerns.","反馈类型":"Feedback type","功能建议":"Feature suggestion","使用问题":"Problem","安全与举报":"Safety & reporting",
  "反馈内容":"Feedback","请尽量描述你遇到的问题或希望增加的功能…":"Describe the problem or feature you would like…","联系邮箱":"Contact email","方便我们进一步联系你":"So we can follow up","提交反馈":"Submit feedback",
  "账号安全":"Account security","通过邮箱找回密码":"Reset password by email","验证码有效期为 15 分钟。设置新密码后，账号锁定会立即解除，旧登录会话也会失效。":"The code is valid for 15 minutes. A new password unlocks the account and ends old sessions.",
  "注册邮箱":"Account email","发送重置验证码":"Send reset code","输入验证码":"Verification code","新密码":"New password","确认新密码":"Confirm new password","重置密码并解锁":"Reset password and unlock",
  "邮件提醒":"Email notifications","未读消息邮件提醒":"Unread message email reminders","每两小时检查一次；有未读私聊时发送邮件提醒。":"Checks every two hours and emails you when chats are unread.","提醒已开启":"Reminders enabled","提醒已关闭":"Reminders disabled",
  "发送":"Send","在线":"Online","礼貌沟通，更容易成交…":"Friendly messages make deals easier…",
  "商品图片预览":"Listing image preview","新头像预览":"New avatar preview","移除细节图":"Remove detail image",
  "全部":"All","家具家居":"Home & furniture","数码电器":"Electronics","教材书籍":"Books & textbooks","自行车":"Bikes","厨房用品":"Kitchen","美妆穿搭":"Fashion & beauty","其他":"Other",
  "伦敦":"London","曼彻斯特":"Manchester","利兹":"Leeds","爱丁堡":"Edinburgh","伯明翰":"Birmingham","格拉斯哥":"Glasgow","布里斯托":"Bristol","谢菲尔德":"Sheffield",
  "诺丁汉":"Nottingham","利物浦":"Liverpool","纽卡斯尔":"Newcastle","牛津":"Oxford","剑桥":"Cambridge","南安普顿":"Southampton","埃克塞特":"Exeter","约克":"York","考文垂":"Coventry","卡迪夫":"Cardiff","贝尔法斯特":"Belfast"
};
const reverseTranslations = Object.fromEntries(Object.entries(translations).map(([zh, en]) => [en, zh]));
const inlineTranslationKeys = [
  "南安普顿","曼彻斯特","贝尔法斯特","纽卡斯尔","谢菲尔德","格拉斯哥","布里斯托","诺丁汉","利物浦","爱丁堡","伯明翰","埃克塞特","考文垂",
  "家具家居","数码电器","教材书籍","厨房用品","美妆穿搭","正常使用痕迹","面交 / 快递","在售中","已售出","已清除",
  "伦敦","利兹","牛津","剑桥","约克","卡迪夫","自行车"
];
let currentLanguage = localStorage.getItem("loopuk_language") === "en" ? "en" : "zh";
let languageMutationGuard = false;

function translatePhrase(value, targetLanguage = currentLanguage) {
  const text = String(value ?? "");
  const dictionary = targetLanguage === "en" ? translations : reverseTranslations;
  if (dictionary[text]) return dictionary[text];
  if (targetLanguage === "en") {
    const patterned = text
      .replace(/^找到 (\d+) 件好物 · 实时来自 Jibao 数据库$/, "Found $1 listings · Live from the Jibao database")
      .replace(/^(\d+) 条评论$/, "$1 comments")
      .replace(/^(\d+)分钟前$/, "$1m ago").replace(/^(\d+)小时前$/, "$1h ago").replace(/^(\d+)天前$/, "$1d ago")
      .replace(/^刚刚$/, "Just now");
    return inlineTranslationKeys.reduce((result, key) => result.replaceAll(key, translations[key]), patterned);
  }
  const patterned = text
    .replace(/^Found (\d+) listings · Live from the Jibao database$/, "找到 $1 件好物 · 实时来自 Jibao 数据库")
    .replace(/^(\d+) comments$/, "$1 条评论")
    .replace(/^(\d+)m ago$/, "$1分钟前").replace(/^(\d+)h ago$/, "$1小时前").replace(/^(\d+)d ago$/, "$1天前")
    .replace(/^Just now$/, "刚刚");
  return [...inlineTranslationKeys].reverse().reduce((result, key) => result.replaceAll(translations[key], key), patterned);
}

function applyLanguage(root = document) {
  languageMutationGuard = true;
  root.querySelectorAll?.("option").forEach(option => {
    if (!option.hasAttribute("value")) option.setAttribute("value", option.value);
  });
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const textNodes = [];
  while (walker.nextNode()) textNodes.push(walker.currentNode);
  textNodes.forEach(node => {
    if (node.parentElement?.closest("script, style")) return;
    const leading = node.nodeValue.match(/^\s*/)?.[0] || "";
    const trailing = node.nodeValue.match(/\s*$/)?.[0] || "";
    const content = node.nodeValue.trim();
    const translated = translatePhrase(content);
    if (content && translated !== content) node.nodeValue = `${leading}${translated}${trailing}`;
  });
  root.querySelectorAll?.("[placeholder], [aria-label], [title], [alt]").forEach(element => {
    ["placeholder","aria-label","title","alt"].forEach(attribute => {
      if (element.hasAttribute(attribute)) element.setAttribute(attribute, translatePhrase(element.getAttribute(attribute)));
    });
  });
  document.documentElement.lang = currentLanguage === "en" ? "en-GB" : "zh-CN";
  document.title = currentLanguage === "en" ? "Jibao · UK Student Marketplace" : "Jibao · 英国留学生二手集市";
  $$("[data-language-toggle]").forEach(toggle => {
    const toggleLabel = currentLanguage === "en" ? "中文" : "EN";
    if (toggle.textContent !== toggleLabel) toggle.textContent = toggleLabel;
    toggle.setAttribute("aria-label", currentLanguage === "en" ? "切换至中文" : "Switch to English");
    toggle.setAttribute("aria-pressed", currentLanguage === "en" ? "true" : "false");
  });
  languageMutationGuard = false;
}

function setLanguage(language) {
  currentLanguage = language === "en" ? "en" : "zh";
  localStorage.setItem("loopuk_language", currentLanguage);
  applyLanguage();
}

const languageObserver = new MutationObserver(mutations => {
  if (languageMutationGuard) return;
  mutations.forEach(mutation => mutation.addedNodes.forEach(node => {
    if (node.nodeType === Node.ELEMENT_NODE) applyLanguage(node);
    if (node.nodeType === Node.TEXT_NODE && node.parentElement) applyLanguage(node.parentElement);
  }));
});

const avatarMarkup = (user, className = "") => user.avatar_url
  ? `<img class="${className} avatar-photo" src="${user.avatar_url}" alt="${escapeHtml(user.display_name || "用户头像")}">`
  : escapeHtml(user.avatar || user.seller_avatar || user.display_name?.[0] || "友");
const transactionMethodLabel = method => ({meetup:"面交", shipping:"快递", either:"面交 / 快递"})[method] || "面交 / 快递";
const productStatusLabel = status => ({active:"在售中", sold:"已售出", cleared:"已清除"})[status] || status;
const saleTypeLabel = type => ({standard:"现货", presale:"预售"})[type] || "现货";
const formatMoney = value => Number(value).toFixed(Number(value) % 1 ? 2 : 0);
const originalPriceMarkup = product => product.original_price !== null && product.original_price !== undefined
  ? `<del class="original-price">£${formatMoney(product.original_price)}</del>`
  : "";
const presaleSummaryMarkup = product => product.sale_type === "presale"
  ? `<div class="presale-summary"><span>预售</span><small>${product.deposit_required ? `需定金 <b>£${formatMoney(product.deposit_amount || 0)}</b>` : "无需定金"}</small></div>`
  : "";
const detailPresaleMarkup = product => product.sale_type === "presale"
  ? `<div class="presale-product-notice"><b>预售商品</b><span>${product.deposit_required ? `<em>需定金</em> £${formatMoney(product.deposit_amount || 0)}` : "<em>无需定金</em>"} · <i>先收集购买意向，具体交付时间与定金请和卖家确认。</i></span></div>`
  : "";

async function api(path, options = {}) {
  const response = await fetch(path, { headers: {"Content-Type":"application/json"}, ...options });
  const data = await response.json();
  if (!response.ok) {
    const error = new Error(data.error || "请求失败");
    error.status = response.status;
    Object.assign(error, data);
    throw error;
  }
  return data;
}

function toast(message) {
  const element = $("#toast");
  element.textContent = message;
  element.classList.add("show");
  setTimeout(() => element.classList.remove("show"), 2200);
}

function openModal(id) {
  $(`#${id}`).classList.add("open");
  document.body.style.overflow = "hidden";
}

function closeModal(id) {
  $(`#${id}`).classList.remove("open");
  document.body.style.overflow = "";
  if (id === "messageModal" && state.messageTimer) clearInterval(state.messageTimer);
  if (id === "profileModal") state.profileEditing = false;
}

function ageLabel(date) {
  const diff = Math.max(0, Date.now() - new Date(date).getTime());
  const minutes = Math.floor(diff / 60000);
  if (minutes < 1) return "刚刚";
  if (minutes < 60) return `${minutes}分钟前`;
  if (minutes < 1440) return `${Math.floor(minutes / 60)}小时前`;
  return `${Math.floor(minutes / 1440)}天前`;
}

async function loadSession() {
  const data = await api("/api/session");
  state.user = data.user;
  $("#headerAvatar").innerHTML = data.user ? avatarMarkup(data.user) : "访";
  $("#profileLabel").textContent = data.user ? "我的" : "登录 / 注册";
  $("#messageBadge").textContent = data.unread_messages;
  $("#messageBadge").classList.toggle("visible", data.unread_messages > 0);
}

function requireAuth() {
  if (state.user) return true;
  openModal("authModal");
  toast("登录后即可使用此功能");
  return false;
}

function renderCategories() {
  $("#categories").innerHTML = categories.map(([name,icon]) => `<button class="category-btn ${name === state.category ? "active" : ""}" data-category="${name}"><span>${icon}</span>${name}</button>`).join("");
}

async function loadProducts() {
  $("#resultCount").textContent = "正在从数据库加载好物…";
  const params = new URLSearchParams({
    q: $("#searchInput").value.trim(),
    category: state.category,
    city: $("#citySelect").value,
    sort: state.sort,
  });
  try {
    const data = await api(`/api/products?${params}`);
    state.products = data.products;
    renderProducts();
    $("#heroProductCount").textContent = `${data.count}+`;
  } catch (error) {
    $("#resultCount").textContent = "数据服务暂时不可用";
    toast(error.message);
  }
}

function renderProducts() {
  $("#resultCount").textContent = `找到 ${state.products.length} 件好物 · 实时来自 Jibao 数据库`;
  $("#emptyState").style.display = state.products.length ? "none" : "block";
  $("#productGrid").style.display = state.products.length ? "grid" : "none";
  $("#productGrid").innerHTML = state.products.map(product => `
    <article class="product-card" data-id="${product.id}">
      <div class="product-image" style="--card-color:${product.color}">
        ${product.image_url ? `<img class="uploaded-product-image" src="${product.image_url}" alt="${escapeHtml(product.title)}">` : `<span>${product.emoji}</span>`}
        <button class="like-btn ${product.liked ? "liked" : ""}" data-like="${product.id}" aria-label="收藏">${product.liked ? "♥" : "♡"}</button>
        ${product.recommendation_score > 90 ? '<i class="recommend-tag">为你推荐</i>' : ""}
      </div>
      <div class="product-body">
        <h3>${escapeHtml(product.title)}</h3><p class="product-desc">${escapeHtml(product.description)}</p>
        ${presaleSummaryMarkup(product)}
        <div class="price-row"><div class="price-stack"><span class="price"><small>£</small>${formatMoney(product.price)}</span>${originalPriceMarkup(product)}</div><button class="seller" data-user-profile="${product.seller_id}"><i class="seller-avatar">${product.seller_avatar_url ? `<img class="avatar-photo" src="${product.seller_avatar_url}" alt="">` : escapeHtml(product.seller_avatar)}</i>${escapeHtml(product.seller_name)} ${product.verified ? `<b class="school-mini-badge">${escapeHtml(product.school)} ✓</b>` : ""}</button></div>
        <div class="product-meta"><span>⌖ ${product.city}</span><span class="transaction-method-tag">${transactionMethodLabel(product.transaction_method)}</span><span>♡ ${product.favorite_count}</span><span>${ageLabel(product.created_at)}</span></div>
      </div>
    </article>`).join("");
}

async function toggleFavorite(id) {
  if (!requireAuth()) return;
  const product = state.products.find(item => item.id === id);
  await api(`/api/favorites/${id}`, { method: product.liked ? "DELETE" : "POST" });
  product.liked = product.liked ? 0 : 1;
  product.favorite_count += product.liked ? 1 : -1;
  renderProducts();
  toast(product.liked ? "已收藏，会影响你的推荐流" : "已取消收藏");
}

async function showDetail(id) {
  const product = await api(`/api/products/${id}`);
  state.activeProduct = product.id;
  $("#detailContent").innerHTML = `<div class="detail-layout">
    <div class="detail-gallery">
      <div class="detail-image" id="detailMainImage" style="--card-color:${product.color}">${product.image_url ? `<img class="uploaded-product-image" src="${product.image_url}" alt="${escapeHtml(product.title)}">` : product.emoji}</div>
      ${product.detail_images.length ? `<div class="detail-thumbnails"><button class="active" data-detail-image="${product.image_url}"><img src="${product.image_url}" alt="首页主图"></button>${product.detail_images.map((image, index) => `<button data-detail-image="${image}"><img src="${image}" alt="细节图 ${index + 1}"></button>`).join("")}</div>` : ""}
    </div>
    <div class="detail-info"><span class="eyebrow">${escapeHtml(product.category)} · ${escapeHtml(product.condition_label)} · ${ageLabel(product.created_at)}</span><h2>${escapeHtml(product.title)}</h2>
    ${product.status === "sold" ? '<div class="sold-product-notice">该商品已售出</div>' : ""}
    ${detailPresaleMarkup(product)}
    <div class="detail-price-line"><span class="price"><small>£</small>${formatMoney(product.price)}</span>${originalPriceMarkup(product)}</div><p>${escapeHtml(product.description)}</p>
    <div class="detail-stats"><span>浏览 ${product.view_count}</span><span>收藏 ${product.favorite_count}</span><span>回复率 ${product.response_rate}%</span></div>
    <div class="detail-transaction-method"><b>交易方式</b><span>${transactionMethodLabel(product.transaction_method)}</span></div>
    <button class="detail-seller seller-profile-link" data-user-profile="${product.seller_id}"><b>${escapeHtml(product.seller_name)} <span class="verified">${product.verified ? `✓ ${escapeHtml(product.school)} 已认证` : ""}</span></b><p>${product.verified ? escapeHtml(product.school) + " · " : ""}${escapeHtml(product.city)} · 查看主页与信用评价 →</p></button>
    <div class="off-platform-note"><b>Jibao 不处理付款</b><span>先在站内沟通商品与交易方式，再由双方自行交换微信等联系方式完成后续手续。</span></div>
    ${state.user && product.seller_id === state.user.id ? '<button class="full-btn muted-btn" disabled>这是你发布的商品</button>' : product.status === "sold" ? '<button class="full-btn muted-btn" disabled>该商品已售出</button>' : `<button class="full-btn" id="contactSeller" data-product="${product.id}">聊聊卖家</button>`}
    </div></div>
    <section class="comments-section"><header><div><span class="eyebrow">公开讨论</span><h3>大家都在聊</h3></div><span id="commentCount">加载中…</span></header>
      <div class="comments-list" id="commentsList"></div>
      ${state.user ? '<form class="comment-form" id="commentForm"><input name="body" maxlength="300" required placeholder="问问成色、尺寸，或者分享你的看法…"><button>发表评论</button></form>' : '<button class="comment-login-btn" data-comment-login>登录后参与讨论</button>'}
    </section>`;
  openModal("detailModal");
  await loadComments(product.id);
}

async function loadComments(productId) {
  const data = await api(`/api/products/${productId}/comments`);
  $("#commentCount").textContent = `${data.count} 条评论`;
  $("#commentsList").innerHTML = data.comments.length ? data.comments.map(comment => `
    <article class="comment-item">
      <div class="comment-avatar">${avatarMarkup(comment)}</div>
      <div><p><b>${escapeHtml(comment.display_name)}</b><span>${comment.verified ? `${escapeHtml(comment.school)} ✓` : "未认证学校"}</span></p><div>${escapeHtml(comment.body)}</div><small>${ageLabel(comment.created_at)}</small></div>
    </article>`).join("") : '<div class="no-comments">还没有评论，来做第一个发言的人吧。</div>';
}

async function loadSuggestions() {
  const query = $("#searchInput").value.trim();
  const data = await api(`/api/search/suggestions?q=${encodeURIComponent(query)}`);
  $("#searchSuggestions").innerHTML = data.suggestions.map(item => `<button data-suggestion="${item}">⌕ ${item}</button>`).join("");
  $("#searchSuggestions").classList.toggle("open", data.suggestions.length > 0);
}

async function openMessages(productId) {
  if (!requireAuth()) return;
  if (productId) {
    const conversation = await api("/api/conversations", { method:"POST", body:JSON.stringify({product_id:productId}) });
    state.activeConversation = conversation.id;
  }
  closeModal("detailModal");
  openModal("messageModal");
  await loadConversations();
  if (state.activeConversation) await loadMessages(state.activeConversation);
  state.messageTimer = setInterval(async () => {
    if ($("#messageModal").classList.contains("open")) {
      await loadConversations(false);
      if (state.activeConversation) await loadMessages(state.activeConversation, false);
    }
  }, 3000);
}

async function loadConversations(selectFirst = true) {
  const data = await api("/api/conversations");
  $("#conversationList").innerHTML = data.conversations.length ? data.conversations.map(item => `
    <button class="conversation-item ${item.id === state.activeConversation ? "active" : ""}" data-conversation="${item.id}">
      <i class="conversation-avatar">${item.other_avatar}</i><span><b>${item.other_name}</b><small>${item.product_emoji} ${item.product_title}</small><em>${item.last_message || "开始聊聊吧"}</em></span>
      ${item.unread ? `<strong>${item.unread}</strong>` : ""}
    </button>`).join("") : '<div class="no-conversation">还没有消息<br><small>从一件喜欢的商品开始聊吧</small></div>';
  if (!state.activeConversation && selectFirst && data.conversations[0]) {
    state.activeConversation = data.conversations[0].id;
    await loadMessages(state.activeConversation);
  }
}

async function loadMessages(conversationId, scroll = true) {
  const conversation = $(`[data-conversation="${conversationId}"]`);
  const title = conversation?.querySelector("small")?.textContent || "商品沟通";
  const other = conversation?.querySelector("b")?.textContent || "卖家";
  const data = await api(`/api/conversations/${conversationId}/messages`);
  $("#chatPanel").innerHTML = `<header class="chat-header"><div><b>${other}</b><small>${title}</small></div><span class="online-label">大学邮箱已认证</span></header>
    <div class="safety-note">Jibao 不经手付款。确认购买意愿后可自行交换微信等联系方式；请勿分享验证码，谨慎预付定金。</div>
    <div class="message-stream" id="messageStream">${data.messages.map(message => `<div class="message-bubble ${message.sender_id === state.user.id ? "mine" : ""}"><span>${message.body}</span><small>${ageLabel(message.created_at)}</small></div>`).join("")}</div>
    <div class="quick-replies"><button data-quick="还在吗？">还在吗？</button><button data-quick="可以小刀吗？">可以小刀吗？</button><button data-quick="方便在哪里面交？">面交地点</button><button data-quick="我想要，可以帮我留一下吗？">帮我留一下</button></div>
    <form class="message-composer" id="messageForm"><input autocomplete="off" name="body" placeholder="礼貌沟通，更容易成交…" required><button>发送</button></form>`;
  if (scroll) $("#messageStream").scrollTop = $("#messageStream").scrollHeight;
  await loadSession();
}

async function sendMessage(body) {
  await api(`/api/conversations/${state.activeConversation}/messages`, { method:"POST", body:JSON.stringify({body}) });
  await loadMessages(state.activeConversation);
  await loadConversations(false);
}

async function showProfile() {
  if (!requireAuth()) return;
  state.profileEditing = false;
  const user = state.user;
  const [summary, listings, favorites] = await Promise.all([
    api("/api/account/summary"),
    api("/api/account/items?type=listings"),
    api("/api/account/items?type=favorites"),
  ]);
  const counts = summary.counts;
  state.accountData = {counts, listings:listings.items, favorites:favorites.items};
  $("#profileContent").innerHTML = `<div class="account-page-layout">
    <aside class="account-page-sidebar">
      <div class="account-identity"><div class="profile-large-avatar">${avatarMarkup(user)}</div><div><h2>${escapeHtml(user.display_name)}</h2><p>⌖ ${escapeHtml(user.city)}</p></div></div>
      <p class="account-sidebar-bio">${escapeHtml(user.bio || "还没有填写个人签名。")}</p>
      <div class="${user.verified ? "account-verified" : "account-unverified"}">${user.verified ? `✓ ${escapeHtml(user.school)} 已认证` : "尚未进行大学邮箱认证"}</div>
      <nav class="account-page-nav">
        <button class="active" data-account-section="overview"><span>⌂</span><b>账户概览</b></button>
        <button data-account-section="listings"><span>▣</span><b>闲置管理</b><em>${counts.listings}</em></button>
        <button data-account-section="favorites"><span>♡</span><b>收藏夹</b><em>${counts.favorites}</em></button>
        <button data-account-section="profile"><span>♙</span><b>资料与认证</b></button>
      </nav>
      <button class="logout-btn account-page-logout" id="logoutButton">退出登录</button>
    </aside>
    <main class="account-page-main">
      <header class="account-workspace-header"><div><span class="eyebrow">个人中心</span><h1 id="accountSectionTitle">账户概览</h1><p>管理你的闲置、收藏与个人身份资料</p></div><button class="primary-btn" id="accountSellButton">＋ 发布新闲置</button></header>
      <div id="accountWorkspace"></div>
    </main>
  </div>`;
  openModal("profileModal");
  $("#logoutButton").onclick = logout;
  $("#accountSellButton").onclick = () => { closeModal("profileModal"); openModal("sellModal"); };
  renderAccountSection("overview");
}

function accountItemMarkup(item, type) {
  return `<article class="account-item">
    <div class="account-item-image ${item.status === "sold" ? "sold" : ""}" style="--account-color:${item.color}">${item.image_url ? `<img src="${item.image_url}" alt="">` : item.emoji}${item.status === "sold" ? "<i>已售出</i>" : ""}</div>
    <div><b>${escapeHtml(item.title)}</b><span>£${formatMoney(item.price)} · ${escapeHtml(item.city)}</span><small><strong class="listing-status ${item.status}">${productStatusLabel(item.status)}</strong> · <span>${saleTypeLabel(item.sale_type)}</span> · <span>${transactionMethodLabel(item.transaction_method)}</span></small></div>
    <div class="account-item-actions"><button data-profile-product="${item.id}">查看</button>${type === "listings" && item.status === "active" ? `<button class="sold-action" data-product-status="${item.id}" data-status="sold">标记已售出</button>` : ""}${type === "listings" && item.status === "sold" ? `<button data-product-status="${item.id}" data-status="active">恢复在售</button><button class="clear-action" data-clear-product="${item.id}">清除</button>` : ""}</div>
  </article>`;
}

function accountItemsMarkup(items, type, limit = null) {
  const visibleItems = limit ? items.slice(0, limit) : items;
  if (!visibleItems.length) {
    const emptyText = type === "listings" ? "暂时没有闲置" : "暂时没有收藏";
    const actionText = type === "listings" ? "开始发布" : "去市场逛逛";
    return `<div class="account-empty"><span>${type === "listings" ? "▣" : "♡"}</span><h3>${emptyText}</h3><button data-account-empty-action="${type}">${actionText}</button></div>`;
  }
  return `<div class="account-items">${visibleItems.map(item => accountItemMarkup(item, type)).join("")}</div>`;
}

function renderAccountSection(section) {
  const data = state.accountData;
  if (!data) return;
  state.profileEditing = false;
  $$(".account-page-nav [data-account-section]").forEach(button => button.classList.toggle("active", button.dataset.accountSection === section));
  const titles = {overview:"账户概览", listings:"闲置管理", favorites:"收藏夹", profile:"资料与认证"};
  $("#accountSectionTitle").textContent = titles[section] || titles.overview;
  if (section === "listings" || section === "favorites") {
    const heading = section === "listings" ? "全部闲置" : "我的收藏";
    $("#accountWorkspace").innerHTML = `<section class="account-content-card"><div class="account-card-heading"><div><span class="eyebrow">${section === "listings" ? "管理商品状态" : "保存喜欢的好物"}</span><h2>${heading}</h2></div><b>${data[section].length}</b></div>${accountItemsMarkup(data[section], section)}</section>`;
    return;
  }
  if (section === "profile") {
    $("#accountWorkspace").innerHTML = `<div class="account-profile-grid">
      <section class="account-content-card account-profile-card"><span class="eyebrow">基本资料</span><h2>${escapeHtml(state.user.display_name)}</h2><p>${escapeHtml(state.user.bio || "还没有填写个人签名。")}</p><dl><div><dt>常用城市</dt><dd>${escapeHtml(state.user.city)}</dd></div><div><dt>回复率</dt><dd>${state.user.response_rate}%</dd></div></dl><button class="edit-profile-btn" id="editProfileButton">编辑头像、名字与签名</button></section>
      <section class="account-content-card account-profile-card"><span class="eyebrow">学校认证</span>${state.user.verified ? `<div class="school-verified-card"><b>✓ ${escapeHtml(state.user.school)} 学生身份</b><span>${escapeHtml(state.user.school_email)}</span></div><h3>已完成认证</h3><p>你的公开主页和商品卡片会展示大学认证标识。</p>` : '<h2>认证大学邮箱</h2><p>认证后，买家和卖家可以更放心地与你沟通。</p><button class="school-verify-btn" id="schoolVerifyButton">认证大学邮箱</button>'}</section>
      <section class="account-content-card account-profile-card account-settings-card"><span class="eyebrow">邮件提醒</span><h2>未读消息邮件提醒</h2><p>每两小时检查一次；有未读私聊时发送邮件提醒。</p><label class="settings-toggle"><span><b id="emailReminderStatus">${state.user.unread_email_notifications_enabled ? "提醒已开启" : "提醒已关闭"}</b><small>${escapeHtml(state.user.email)}</small></span><input id="unreadEmailReminderToggle" type="checkbox" ${state.user.unread_email_notifications_enabled ? "checked" : ""}><i></i></label></section>
    </div>`;
    $("#editProfileButton").onclick = renderProfileEditor;
    if ($("#schoolVerifyButton")) $("#schoolVerifyButton").onclick = renderSchoolVerification;
    return;
  }
  $("#accountWorkspace").innerHTML = `<div class="account-overview-stats">
      <button data-account-section="listings"><b>${data.counts.listings}</b><span>我的闲置</span><small>管理在售与已售出商品 →</small></button>
      <button data-account-section="favorites"><b>${data.counts.favorites}</b><span>我的收藏</span><small>查看保存的好物 →</small></button>
      <div><b>${data.counts.followers}</b><span>粉丝</span><small>${data.counts.following} 关注</small></div>
      <div><b>${state.user.response_rate}%</b><span>回复率</span><small>及时回复更容易成交</small></div>
    </div>
    <section class="account-content-card"><div class="account-card-heading"><div><span class="eyebrow">闲置管理</span><h2>最近发布</h2></div><button data-account-section="listings">查看全部</button></div>${accountItemsMarkup(data.listings, "listings", 3)}</section>
    <section class="account-content-card"><div class="account-card-heading"><div><span class="eyebrow">收藏夹</span><h2>最近收藏</h2></div><button data-account-section="favorites">查看全部</button></div>${accountItemsMarkup(data.favorites, "favorites", 3)}</section>`;
}

function renderProfileEditor() {
  const user = state.user;
  state.profileEditing = true;
  state.avatarData = null;
  $("#accountSectionTitle").textContent = "编辑个人资料";
  $("#accountWorkspace").innerHTML = `<section class="account-content-card account-form-card"><span class="eyebrow">自定义个人中心</span><h2 class="profile-edit-title">编辑个人资料</h2>
    <form class="profile-edit-form" id="profileEditForm">
      <label class="profile-avatar-editor"><input id="avatarInput" type="file" accept="image/jpeg,image/png,image/webp"><span id="avatarPreview">${avatarMarkup(user)}</span><b>更换头像</b></label>
      <label>昵称<input name="display_name" maxlength="30" required value="${escapeHtml(user.display_name)}"></label>
      <label>个人签名<textarea name="bio" maxlength="160" rows="3" placeholder="介绍一下你自己和你常出的闲置…">${escapeHtml(user.bio || "")}</textarea></label>
      <label>常用城市<select name="city">${cities.map(city => `<option ${city === user.city ? "selected" : ""}>${city}</option>`).join("")}</select></label>
      <div class="profile-edit-actions"><button type="button" id="cancelProfileEdit">取消</button><button class="primary-btn" type="submit">保存修改</button></div>
    </form></section>`;
  $("#cancelProfileEdit").onclick = () => renderAccountSection("profile");
}

function renderSchoolVerification() {
  state.profileEditing = true;
  state.schoolVerificationEmail = null;
  $("#accountSectionTitle").textContent = "绑定大学邮箱";
  $("#accountWorkspace").innerHTML = `<section class="account-content-card account-form-card"><span class="eyebrow">学生身份认证</span><h2 class="profile-edit-title">绑定大学邮箱</h2>
    <div class="verification-explainer">登录邮箱可以是任何邮箱。认证时需使用英国大学 <b>.ac.uk</b> 邮箱，每个大学邮箱只能绑定一个 Jibao 账户。</div>
    <form class="profile-edit-form" id="schoolVerificationRequestForm">
      <label>大学名称<input required name="school_name" placeholder="例如 University College London"></label>
      <label>大学邮箱<input required type="email" name="school_email" placeholder="name@university.ac.uk"></label>
      <div class="profile-edit-actions"><button type="button" id="cancelSchoolVerify">取消</button><button class="primary-btn" type="submit">发送验证码</button></div>
    </form><div id="verificationCodeArea"></div></section>`;
  $("#cancelSchoolVerify").onclick = () => renderAccountSection("profile");
}

function renderVerificationCodeForm(email, developmentCode) {
  $("#verificationCodeArea").innerHTML = `${developmentCode ? `<div class="development-code">本地开发验证码：<b>${developmentCode}</b><small>正式上线时将由邮件服务发送，不会显示在页面上。</small></div>` : '<div class="password-reset-notice">验证码已发送至你的大学邮箱，请检查收件箱与垃圾邮件文件夹。</div>'}
    <form class="profile-edit-form verification-code-form" id="schoolVerificationConfirmForm">
      <label>输入验证码<input required name="code" inputmode="numeric" maxlength="6" placeholder="6 位验证码"></label>
      <button class="primary-btn" type="submit">完成大学认证</button>
    </form>`;
  state.schoolVerificationEmail = email;
}

async function showPublicProfile(userId) {
  state.publicProfileId = userId;
  const data = await api(`/api/users/${userId}/profile`);
  const user = data.user;
  const summary = data.review_summary;
  const tagEntries = Object.entries(summary.tags).sort((a,b) => b[1] - a[1]);
  $("#publicProfileContent").innerHTML = `<section class="public-profile-header">
      <div class="public-profile-avatar">${avatarMarkup(user)}</div>
      <div><span class="eyebrow">Jibao 社区主页</span><h2>${escapeHtml(user.display_name)}</h2><p>${escapeHtml(user.bio || "这个用户还没有填写签名。")}</p><small>⌖ ${escapeHtml(user.city)} ${user.verified ? `· <b class="verified">✓ ${escapeHtml(user.school)} 已认证</b>` : ""}</small></div>
      ${state.user?.id === user.id ? "" : `<button class="follow-btn ${user.is_following ? "following" : ""}" data-follow-user="${user.id}">${user.is_following ? "已关注" : "＋ 关注"}</button>`}
    </section>
    <div class="public-profile-stats"><div><b>${user.product_count}</b><small>宝贝</small></div><div><b>${user.follower_count}</b><small>粉丝</small></div><div><b>${user.following_count}</b><small>关注</small></div><div><b>${summary.good}</b><small>好评</small></div></div>
    <div class="credit-heading"><div><span class="eyebrow">信用及评价</span><h3>${summary.total} 条真实交易评价</h3></div><span class="credit-badge">${summary.total ? Math.round(summary.good / summary.total * 100) : 100}% 好评</span></div>
    <div class="review-filters"><button class="active" data-review-filter="all">全部 ${summary.total}</button><button data-review-filter="good">好评 ${summary.good}</button><button data-review-filter="buyer">来自买家 ${summary.from_buyers}</button><button data-review-filter="seller">来自卖家 ${summary.from_sellers}</button>${tagEntries.slice(0,4).map(([tag,count]) => `<button data-review-filter="${escapeHtml(tag)}">${escapeHtml(tag)} ${count}</button>`).join("")}</div>
    <div class="public-profile-products"><h3>在售好物</h3><div class="mini-product-grid">${data.products.length ? data.products.map(product => `<button data-profile-product="${product.id}"><span style="--mini-color:${product.color}">${product.image_url ? `<img src="${product.image_url}" alt="">` : product.emoji}</span><b>${escapeHtml(product.title)}</b><small>${product.sale_type === "presale" ? "<em>预售</em> · " : ""}£${formatMoney(product.price)}</small></button>`).join("") : "<p>暂时没有在售商品</p>"}</div></div>
    <div class="profile-reviews"><h3>信用评价</h3><div id="profileReviewsList"></div></div>`;
  renderProfileReviews(data.reviews, "all");
  openModal("publicProfileModal");
  $$("[data-review-filter]").forEach(button => button.onclick = () => {
    $$("[data-review-filter]").forEach(item => item.classList.toggle("active", item === button));
    renderProfileReviews(data.reviews, button.dataset.reviewFilter);
  });
}

function renderProfileReviews(reviews, filter) {
  const filtered = reviews.filter(review => filter === "all" || review.rating === filter || review.reviewer_role === filter || review.tags.split(",").includes(filter));
  $("#profileReviewsList").innerHTML = filtered.length ? filtered.map(review => `<article class="credit-review">
    <div class="comment-avatar">${review.reviewer_avatar_url ? `<img class="avatar-photo" src="${review.reviewer_avatar_url}" alt="">` : escapeHtml(review.reviewer_avatar)}</div>
    <div><p><b>${escapeHtml(review.reviewer_name)}</b><span>${review.reviewer_role === "buyer" ? "买家评价" : "卖家评价"}</span></p><div class="review-rating">${review.rating === "good" ? "😊 好评" : review.rating === "neutral" ? "中评" : "待改进"}</div><div>${escapeHtml(review.body)}</div><div class="review-tags">${review.tags.split(",").filter(Boolean).map(tag => `<i>${escapeHtml(tag)}</i>`).join("")}</div><small>${ageLabel(review.created_at)}</small></div>
  </article>`).join("") : '<div class="no-comments">暂无符合条件的评价</div>';
}

async function toggleFollow(userId, button) {
  if (!requireAuth()) return;
  const following = button.classList.contains("following");
  await api(`/api/users/${userId}/follow`, {method:following ? "DELETE" : "POST", body:following ? undefined : "{}"});
  await showPublicProfile(userId);
  toast(following ? "已取消关注" : "已关注");
}

async function showAccountList(type) {
  if (!$("#profileModal").classList.contains("open")) await showProfile();
  renderAccountSection(type);
}

async function logout() {
  await api("/api/auth/logout", {method:"POST", body:"{}"});
  state.user = null;
  closeModal("profileModal");
  await Promise.all([loadSession(), loadProducts()]);
  toast("已退出登录");
}

async function submitAuth(path, form) {
  const payload = Object.fromEntries(new FormData(form));
  try {
    await api(path, {method:"POST", body:JSON.stringify(payload)});
    form.reset();
    closeModal("authModal");
    await Promise.all([loadSession(), loadProducts()]);
    toast(path.endsWith("register") ? "注册成功，欢迎加入 Jibao" : "登录成功");
  } catch (error) {
    if (path.endsWith("login") && error.retry_after_seconds) startLoginCooldown(error.retry_after_seconds);
    toast(error.message);
  }
}

function startLoginCooldown(totalSeconds) {
  if (state.loginCooldownTimer) clearInterval(state.loginCooldownTimer);
  const cooldown = $("#loginCooldown");
  const submit = $("#loginForm button[type='submit']");
  const endAt = Date.now() + Number(totalSeconds) * 1000;
  const update = () => {
    const remaining = Math.max(0, Math.ceil((endAt - Date.now()) / 1000));
    if (!remaining) {
      clearInterval(state.loginCooldownTimer);
      state.loginCooldownTimer = null;
      cooldown.classList.remove("visible");
      cooldown.textContent = "";
      submit.disabled = false;
      return;
    }
    const hours = Math.floor(remaining / 3600);
    const minutes = Math.floor((remaining % 3600) / 60);
    const seconds = remaining % 60;
    cooldown.textContent = `账号冷却中：${hours}小时 ${minutes}分 ${seconds}秒后可重试，或立即找回密码`;
    cooldown.classList.add("visible");
    submit.disabled = true;
  };
  update();
  state.loginCooldownTimer = setInterval(update, 1000);
}

function clearLoginCooldown() {
  if (state.loginCooldownTimer) clearInterval(state.loginCooldownTimer);
  state.loginCooldownTimer = null;
  $("#loginCooldown").classList.remove("visible");
  $("#loginCooldown").textContent = "";
  $("#loginForm button[type='submit']").disabled = false;
}

function registrationPasswordState() {
  const password = $("#registerForm input[name='password']").value;
  const confirmation = $("#registerForm input[name='password_confirm']").value;
  return {
    password,
    confirmation,
    rules: {
      length: password.length >= 10 && password.length <= 128,
      letter: /[A-Za-z]/.test(password),
      number: /\d/.test(password),
      space: password.length > 0 && !/\s/.test(password),
    },
  };
}

function renderRegistrationPasswordState() {
  const state = registrationPasswordState();
  $$("[data-password-rule]").forEach(element => {
    const valid = state.rules[element.dataset.passwordRule];
    element.classList.toggle("valid", valid);
    element.classList.toggle("invalid", state.password.length > 0 && !valid);
  });
  const match = $("#passwordMatch");
  const hasConfirmation = state.confirmation.length > 0;
  const matches = hasConfirmation && state.password === state.confirmation;
  match.textContent = !hasConfirmation ? "请再次输入密码进行确认" : matches ? "两次密码输入一致" : "两次输入的密码不一致";
  match.classList.toggle("valid", matches);
  match.classList.toggle("invalid", hasConfirmation && !matches);
}

function validateRegistrationForm() {
  const state = registrationPasswordState();
  if (!Object.values(state.rules).every(Boolean)) {
    toast("密码需要至少 10 位，同时包含字母和数字，且不能含空格");
    return false;
  }
  if (state.password !== state.confirmation) {
    toast("两次输入的密码不一致");
    return false;
  }
  return true;
}

$("#categories").addEventListener("click", event => {
  const button = event.target.closest("[data-category]");
  if (!button) return;
  state.category = button.dataset.category;
  renderCategories();
  loadProducts();
});

$("#productGrid").addEventListener("click", event => {
  const like = event.target.closest("[data-like]");
  if (like) return toggleFavorite(Number(like.dataset.like));
  const profile = event.target.closest("[data-user-profile]");
  if (profile) return showPublicProfile(Number(profile.dataset.userProfile));
  const card = event.target.closest("[data-id]");
  if (card) showDetail(Number(card.dataset.id));
});

$("#detailContent").addEventListener("click", event => {
  const contact = event.target.closest("#contactSeller");
  if (contact) openMessages(Number(contact.dataset.product));
  const detailImage = event.target.closest("[data-detail-image]");
  if (detailImage) {
    $("#detailMainImage").innerHTML = `<img class="uploaded-product-image" src="${detailImage.dataset.detailImage}" alt="商品图片">`;
    $$("[data-detail-image]").forEach(button => button.classList.toggle("active", button === detailImage));
  }
  const profile = event.target.closest("[data-user-profile]");
  if (profile) showPublicProfile(Number(profile.dataset.userProfile));
  if (event.target.closest("[data-comment-login]")) requireAuth();
});

$("#detailContent").addEventListener("submit", async event => {
  if (event.target.id !== "commentForm") return;
  event.preventDefault();
  if (!requireAuth()) return;
  const body = new FormData(event.target).get("body").trim();
  if (!body) return;
  try {
    await api(`/api/products/${state.activeProduct}/comments`, {method:"POST", body:JSON.stringify({body})});
    event.target.reset();
    await loadComments(state.activeProduct);
    toast("评论已发布");
  } catch (error) { toast(error.message); }
});

$("#searchInput").addEventListener("input", () => { clearTimeout(window.searchDelay); window.searchDelay = setTimeout(loadSuggestions, 180); });
$("#searchInput").addEventListener("focus", loadSuggestions);
$("#searchInput").addEventListener("keydown", event => { if (event.key === "Enter") { event.preventDefault(); $("#searchButton").click(); } });
$("#searchSuggestions").addEventListener("click", event => {
  const button = event.target.closest("[data-suggestion]");
  if (!button) return;
  $("#searchInput").value = button.dataset.suggestion;
  $("#searchSuggestions").classList.remove("open");
  loadProducts();
  $("#market").scrollIntoView();
});
document.addEventListener("click", event => { if (!event.target.closest(".search-shell")) $("#searchSuggestions").classList.remove("open"); });
$("#searchButton").onclick = () => { $("#searchSuggestions").classList.remove("open"); loadProducts(); $("#market").scrollIntoView(); };
$("#citySelect").onchange = loadProducts;
$$("[data-sort]").forEach(button => button.addEventListener("click", () => {
  state.sort = button.dataset.sort;
  $$("[data-sort]").forEach(item => item.classList.toggle("active", item.dataset.sort === state.sort));
  loadProducts();
}));
$("#browseButton").onclick = () => $("#market").scrollIntoView();
$("#clearanceButton").onclick = () => { $("#searchInput").value = "毕业"; state.category = "全部"; renderCategories(); loadProducts(); $("#market").scrollIntoView(); };
["openSell","heroSell","mobileSell"].forEach(id => $(`#${id}`).onclick = () => { if (requireAuth()) openModal("sellModal"); });
["messageButton","mobileMessages"].forEach(id => $(`#${id}`).onclick = event => { event.preventDefault(); openMessages(); });
["profileButton","mobileProfile"].forEach(id => $(`#${id}`).onclick = event => { event.preventDefault(); showProfile(); });
$$("[data-close]").forEach(button => button.onclick = () => closeModal(button.dataset.close));
$$(".modal-backdrop").forEach(element => element.addEventListener("click", event => {
  if (event.target !== element) return;
  if (element.id === "profileModal" && state.profileEditing) {
    toast("资料正在编辑中，请保存或点击取消");
    return;
  }
  closeModal(element.id);
}));

$("#publicProfileContent").addEventListener("click", event => {
  const follow = event.target.closest("[data-follow-user]");
  if (follow) return toggleFollow(Number(follow.dataset.followUser), follow);
  const product = event.target.closest("[data-profile-product]");
  if (product) { closeModal("publicProfileModal"); showDetail(Number(product.dataset.profileProduct)); }
});

$("#accountListContent").addEventListener("click", async event => {
  const product = event.target.closest("[data-profile-product]");
  if (product) { closeModal("accountListModal"); return showDetail(Number(product.dataset.profileProduct)); }
  const statusButton = event.target.closest("[data-product-status]");
  if (statusButton) {
    const status = statusButton.dataset.status;
    await api(`/api/products/${statusButton.dataset.productStatus}/status`, {method:"POST", body:JSON.stringify({status})});
    toast(status === "sold" ? "已标记为售出，并从公开市场下架" : "商品已恢复在售");
    await loadProducts();
    return showAccountList("listings");
  }
  const clearButton = event.target.closest("[data-clear-product]");
  if (clearButton) {
    if (!window.confirm("清除后商品不会再显示在个人中心，但后台仍会保留状态记录。确定清除吗？")) return;
    await api(`/api/products/${clearButton.dataset.clearProduct}`, {method:"DELETE"});
    toast("已从个人中心清除");
    return showAccountList("listings");
  }
});

$("#profileContent").addEventListener("click", async event => {
  const sectionButton = event.target.closest("[data-account-section]");
  if (sectionButton) return renderAccountSection(sectionButton.dataset.accountSection);
  const emptyAction = event.target.closest("[data-account-empty-action]");
  if (emptyAction) {
    closeModal("profileModal");
    if (emptyAction.dataset.accountEmptyAction === "listings") return openModal("sellModal");
    $("#market").scrollIntoView();
    return;
  }
  const product = event.target.closest("[data-profile-product]");
  if (product) {
    closeModal("profileModal");
    return showDetail(Number(product.dataset.profileProduct));
  }
  const statusButton = event.target.closest("[data-product-status]");
  if (statusButton) {
    const status = statusButton.dataset.status;
    await api(`/api/products/${statusButton.dataset.productStatus}/status`, {method:"POST", body:JSON.stringify({status})});
    toast(status === "sold" ? "已标记为售出，并从公开市场下架" : "商品已恢复在售");
    await Promise.all([loadProducts(), showProfile()]);
    return renderAccountSection("listings");
  }
  const clearButton = event.target.closest("[data-clear-product]");
  if (clearButton) {
    if (!window.confirm("清除后商品不会再显示在个人中心，但后台仍会保留状态记录。确定清除吗？")) return;
    await api(`/api/products/${clearButton.dataset.clearProduct}`, {method:"DELETE"});
    toast("已从个人中心清除");
    await showProfile();
    return renderAccountSection("listings");
  }
});

$("#conversationList").addEventListener("click", async event => {
  const item = event.target.closest("[data-conversation]");
  if (!item) return;
  state.activeConversation = Number(item.dataset.conversation);
  await loadConversations(false);
  await loadMessages(state.activeConversation);
});

$("#chatPanel").addEventListener("click", event => {
  const quick = event.target.closest("[data-quick]");
  if (quick) sendMessage(quick.dataset.quick);
});

$("#chatPanel").addEventListener("submit", event => {
  if (event.target.id !== "messageForm") return;
  event.preventDefault();
  const body = new FormData(event.target).get("body").trim();
  if (body) sendMessage(body);
});

$$("[data-auth-tab]").forEach(button => button.addEventListener("click", () => {
  $$("[data-auth-tab]").forEach(item => item.classList.toggle("active", item === button));
  $("#loginForm").classList.toggle("active", button.dataset.authTab === "login");
  $("#registerForm").classList.toggle("active", button.dataset.authTab === "register");
}));

$("#loginForm").addEventListener("submit", event => {
  event.preventDefault();
  submitAuth("/api/auth/login", event.target);
});

$("#registerForm").addEventListener("submit", event => {
  event.preventDefault();
  if (!validateRegistrationForm()) return;
  submitAuth("/api/auth/register", event.target);
});
$("#registerForm input[name='password']").addEventListener("input", renderRegistrationPasswordState);
$("#registerForm input[name='password_confirm']").addEventListener("input", renderRegistrationPasswordState);

$("#forgotPasswordButton").addEventListener("click", () => {
  const email = $("#loginForm input[name='email']").value.trim();
  closeModal("authModal");
  $("#passwordResetRequestForm").reset();
  $("#passwordResetRequestForm input[name='email']").value = email;
  $("#passwordResetConfirmArea").innerHTML = "";
  state.passwordResetEmail = null;
  openModal("passwordResetModal");
});

$("#passwordResetRequestForm").addEventListener("submit", async event => {
  event.preventDefault();
  const email = new FormData(event.target).get("email").trim().toLowerCase();
  try {
    const data = await api("/api/auth/password-reset/request", {method:"POST", body:JSON.stringify({email})});
    state.passwordResetEmail = email;
    $("#passwordResetConfirmArea").innerHTML = `<div class="password-reset-notice">${escapeHtml(data.message)}${data.development_code ? `<b>${data.development_code}</b><small>本地开发环境会显示验证码；正式上线后由邮件发送。</small>` : ""}</div>
      <form class="password-reset-confirm-form" id="passwordResetConfirmForm">
        <label>输入验证码<input required name="code" inputmode="numeric" maxlength="6" placeholder="6 位验证码"></label>
        <label>新密码<input required minlength="10" maxlength="128" type="password" name="password" autocomplete="new-password" placeholder="至少 10 位，同时包含字母和数字"></label>
        <label>确认新密码<input required minlength="10" maxlength="128" type="password" name="password_confirm" autocomplete="new-password" placeholder="再次输入相同密码"></label>
        <button class="primary-btn" type="submit">重置密码并解锁</button>
      </form>`;
    toast("重置验证码已生成，有效期 15 分钟");
  } catch (error) { toast(error.message); }
});

$("#passwordResetConfirmArea").addEventListener("submit", async event => {
  if (event.target.id !== "passwordResetConfirmForm") return;
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.target));
  payload.email = state.passwordResetEmail;
  try {
    const data = await api("/api/auth/password-reset/confirm", {method:"POST", body:JSON.stringify(payload)});
    closeModal("passwordResetModal");
    openModal("authModal");
    $("#loginForm input[name='email']").value = state.passwordResetEmail;
    $("#loginForm input[name='password']").value = "";
    state.passwordResetEmail = null;
    clearLoginCooldown();
    toast(data.message);
  } catch (error) { toast(error.message); }
});

$("#openFeedback").addEventListener("click", () => {
  $("#feedbackForm").reset();
  $("#feedbackForm input[name='contact_email']").value = state.user?.email || "";
  openModal("feedbackModal");
});

$("#feedbackForm").addEventListener("submit", async event => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.target));
  try {
    const data = await api("/api/feedback", {method:"POST", body:JSON.stringify(payload)});
    event.target.reset();
    closeModal("feedbackModal");
    toast(data.message);
  } catch (error) { toast(error.message); }
});

function readImageFile(file) {
  return new Promise(resolve => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.readAsDataURL(file);
  });
}

async function handleMainImageInput(event) {
  const file = event.target.files[0];
  if (!file) return;
  if (file.size > 5 * 1024 * 1024) {
    event.target.value = "";
    return toast("商品图片不能超过 5MB");
  }
  if (!["image/jpeg","image/png","image/webp"].includes(file.type)) {
    event.target.value = "";
    return toast("请选择 JPG、PNG 或 WebP 图片");
  }
  state.imageData = await readImageFile(file);
  $("#imageUploadBox").classList.add("has-image");
  $("#imageUploadBox").innerHTML = `<img src="${state.imageData}" alt="商品图片预览">`;
  event.target.value = "";
}

async function handleDetailImageInput(event) {
  const files = [...event.target.files];
  if (state.detailImageData.length + files.length > 6) {
    event.target.value = "";
    return toast(`宝贝细节图最多 6 张，目前已选择 ${state.detailImageData.length} 张`);
  }
  const invalid = files.find(file => file.size > 5 * 1024 * 1024 || !["image/jpeg","image/png","image/webp"].includes(file.type));
  if (invalid) {
    event.target.value = "";
    return toast("每张细节图须为 5MB 内的 JPG、PNG 或 WebP 图片");
  }
  state.detailImageData.push(...await Promise.all(files.map(readImageFile)));
  event.target.value = "";
  renderDetailImagePreviews();
}

$("#productImageInput").addEventListener("change", handleMainImageInput);
$("#productCameraInput").addEventListener("change", handleMainImageInput);
$("#productDetailImagesInput").addEventListener("change", handleDetailImageInput);
$("#productDetailCameraInput").addEventListener("change", handleDetailImageInput);
$$("input[name='sale_type'], input[name='deposit_required']").forEach(input => {
  input.addEventListener("change", syncPresaleControls);
});

function syncPresaleControls() {
  const form = $("#sellForm");
  const saleType = new FormData(form).get("sale_type") || "standard";
  const isPresale = saleType === "presale";
  const depositRequired = isPresale && form.querySelector("input[name='deposit_required'][value='1']").checked;
  const settings = $("#presaleSettings");
  const amountRow = $("#depositAmountRow");
  const amountInput = form.elements.deposit_amount;
  settings.classList.toggle("hidden", !isPresale);
  amountRow.classList.toggle("hidden", !depositRequired);
  $$("input[name='deposit_required']").forEach(input => {
    input.disabled = !isPresale;
  });
  amountInput.disabled = !depositRequired;
  amountInput.required = depositRequired;
  if (!isPresale || !depositRequired) amountInput.value = "";
}
syncPresaleControls();

function renderDetailImagePreviews() {
  $("#detailImagesPreview").innerHTML = state.detailImageData.map((image, index) => `
    <span><img src="${image}" alt="细节图 ${index + 1}"><button type="button" data-remove-detail-image="${index}" aria-label="移除细节图">×</button><small>${index + 1}</small></span>
  `).join("");
}

$("#detailImagesPreview").addEventListener("click", event => {
  const remove = event.target.closest("[data-remove-detail-image]");
  if (!remove) return;
  event.preventDefault();
  state.detailImageData.splice(Number(remove.dataset.removeDetailImage), 1);
  $("#productDetailImagesInput").value = "";
  $("#productDetailCameraInput").value = "";
  renderDetailImagePreviews();
});

$("#profileContent").addEventListener("change", event => {
  if (event.target.id === "unreadEmailReminderToggle") {
    const enabled = event.target.checked;
    api("/api/account/settings", {method:"POST", body:JSON.stringify({unread_email_notifications_enabled:enabled})})
      .then(() => {
        state.user.unread_email_notifications_enabled = enabled ? 1 : 0;
        $("#emailReminderStatus").textContent = enabled ? "提醒已开启" : "提醒已关闭";
        toast(enabled ? "未读消息邮件提醒已开启" : "未读消息邮件提醒已关闭");
      })
      .catch(error => {
        event.target.checked = !enabled;
        toast(error.message);
      });
    return;
  }
  if (event.target.id !== "avatarInput") return;
  const file = event.target.files[0];
  if (!file) return;
  if (file.size > 5 * 1024 * 1024 || !["image/jpeg","image/png","image/webp"].includes(file.type)) {
    event.target.value = "";
    return toast("头像仅支持 5MB 内的 JPG、PNG 或 WebP 图片");
  }
  const reader = new FileReader();
  reader.onload = () => {
    state.avatarData = reader.result;
    $("#avatarPreview").innerHTML = `<img class="avatar-photo" src="${reader.result}" alt="新头像预览">`;
  };
  reader.readAsDataURL(file);
});

$("#profileContent").addEventListener("submit", async event => {
  event.preventDefault();
  if (event.target.id === "schoolVerificationRequestForm") {
    const payload = Object.fromEntries(new FormData(event.target));
    try {
      const data = await api("/api/school-verification/request", {method:"POST", body:JSON.stringify(payload)});
      renderVerificationCodeForm(payload.school_email, data.development_code);
      toast("验证码已生成，有效期 15 分钟");
    } catch (error) { toast(error.message); }
    return;
  }
  if (event.target.id === "schoolVerificationConfirmForm") {
    const payload = Object.fromEntries(new FormData(event.target));
    payload.school_email = state.schoolVerificationEmail;
    try {
      await api("/api/school-verification/confirm", {method:"POST", body:JSON.stringify(payload)});
      await Promise.all([loadSession(), loadProducts()]);
      showProfile();
      toast("大学邮箱认证成功");
    } catch (error) { toast(error.message); }
    return;
  }
  if (event.target.id !== "profileEditForm") return;
  const payload = Object.fromEntries(new FormData(event.target));
  payload.avatar_data = state.avatarData;
  try {
    const data = await api("/api/profile", {method:"POST", body:JSON.stringify(payload)});
    state.user = data.user;
    state.avatarData = null;
    await Promise.all([loadSession(), loadProducts()]);
    showProfile();
    toast("个人资料已更新");
  } catch (error) { toast(error.message); }
});

$("#sellForm").addEventListener("submit", async event => {
  event.preventDefault();
  const payload = Object.fromEntries(new FormData(event.target));
  if (!state.imageData) return toast("请先上传一张宝贝首页主图");
  if (payload.sale_type !== "presale") {
    payload.deposit_required = "0";
    payload.deposit_amount = "";
  } else if (payload.deposit_required !== "1") {
    payload.deposit_amount = "";
  }
  payload.image_data = state.imageData;
  payload.detail_image_data = state.detailImageData;
  try {
    await api("/api/products", { method:"POST", body:JSON.stringify(payload) });
    closeModal("sellModal");
    event.target.reset();
    state.imageData = null;
    state.detailImageData = [];
    $("#imageUploadBox").classList.remove("has-image");
    $("#imageUploadBox").innerHTML = "<b>＋ 选择首页主图</b><small>用于商品首页卡片，支持 JPG、PNG、WebP，最大 5MB</small>";
    renderDetailImagePreviews();
    syncPresaleControls();
    state.category = "全部";
    state.sort = "latest";
    renderCategories();
    await loadProducts();
    toast("发布成功，商品已保存到数据库");
    $("#market").scrollIntoView();
  } catch (error) { toast(error.message); }
});

async function start() {
  $$("[data-language-toggle]").forEach(toggle => toggle.addEventListener("click", () => setLanguage(currentLanguage === "zh" ? "en" : "zh")));
  applyLanguage();
  languageObserver.observe(document.body, {childList:true, subtree:true});
  renderCategories();
  try { await Promise.all([loadSession(), loadProducts()]); }
  catch (error) { toast("请通过 server.py 启动完整平台"); }
}
start();
