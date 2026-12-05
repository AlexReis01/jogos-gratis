(function(){
  "use strict";
  const DATA_URL = "data.json";
  const $ = (id) => document.getElementById(id);
  const state = { offers: [], currentPage: 1, pageSize: 20, pageSignature: "", gridColumns: readGridColumns(), type: "all", genre: "all", offerKind: "all", platforms: readPlatformSelection(), query: "", saved: new Set(readSaved()), extraFilters: { multiplayer: false, coop: false, online: false, age: "all" } };
  function readSaved(){ try { return JSON.parse(localStorage.getItem("notgames-kiko-saved") || "[]"); } catch (_) { return []; } }
  function readGridColumns(){ try { const value=Number(localStorage.getItem("notgames-kiko-grid-columns")); return Number.isInteger(value)&&value>=1&&value<=4?value:(window.matchMedia("(max-width: 620px)").matches?1:3); } catch (_) { return window.matchMedia("(max-width: 620px)").matches?1:3; } }
  function setGridColumns(value){ const columns=Number(value); if(!Number.isInteger(columns)||columns<1||columns>4)return; state.gridColumns=columns; try{localStorage.setItem("notgames-kiko-grid-columns",String(columns));}catch(_){} renderGridLayout(); }
  function renderGridLayout(){ const grid=$("offerGrid"),controls=$("gridLayoutControls"); if(!grid||!controls)return; grid.style.setProperty("--offer-columns",String(state.gridColumns)); controls.querySelectorAll("button[data-grid-columns]").forEach(button=>{const active=Number(button.dataset.gridColumns)===state.gridColumns;button.classList.toggle("active",active);button.setAttribute("aria-pressed",String(active));}); }
  document.addEventListener("click",event=>{ const target=event.target; if(!(target instanceof Element))return; const button=target.closest("#gridLayoutControls button[data-grid-columns]"); if(!button)return; event.preventDefault(); setGridColumns(button.dataset.gridColumns); },true);
  function persistSaved(){ try { localStorage.setItem("notgames-kiko-saved", JSON.stringify([...state.saved])); } catch (_) {} }
  function readPlatformSelection(){ try { const raw=localStorage.getItem("notgames-kiko-platforms"); return raw===null ? null : new Set(JSON.parse(raw)); } catch (_) { return null; } }
  function readKnownPlatforms(){ try { const raw=localStorage.getItem("notgames-kiko-platform-catalog"); return raw===null ? null : JSON.parse(raw); } catch (_) { return null; } }
  function persistPlatforms(){ try { localStorage.setItem("notgames-kiko-platforms", JSON.stringify([...state.platforms])); } catch (_) {} }
  function clean(value){ return String(value == null ? "" : value).trim(); }
  function platformList(offer){ return clean(offer.plataformas || offer.platforms).split(",").map(x=>x.trim()).filter(Boolean); }
  function normalizedType(offer){ const t=clean(offer.tipo || offer.type).toLowerCase(); if(t.includes("loot")||t.includes("dlc")||t.includes("item")) return "loot"; if(t.includes("beta") || t.includes("early access")) return "beta"; return "game"; }
  function offerId(offer){ return clean(offer.id || offer.link || offer.titulo || offer.title); }
  function offerGenres(offer){
    const raw=[offer.genero,offer.genre,offer.categoria,offer.titulo,offer.title,offer.descricao,offer.description].map(clean).join(" ").toLocaleLowerCase("pt-BR");
    const text=raw.normalize("NFD").replace(/[\u0300-\u036f]/g," ");
    const rules=[
      ["Adultos",/\badult(?:o|os|a|as)?\b|\badults? only\b|\b18\s*\+\b|\+\s*18\b|\bnsfw\b|\berotic[oa]s?\b|\bhentai\b|\bsexual content\b|\badult content\b|\bmature content\b|\bnudity\b|\bpeg[iy]\s*18\b|\besrb\s*ao\b/],
      ["RPG",/\brpg\b|role.?playing|j.?rpg|crpg|mmorpg|arpg/],
      ["MMO",/\bmmo\b|massively multiplayer|mmorpg/],
      ["Luta",/\bfighting\b|\bfighter\b|\bversus\b|\bvs\b|\bluta\b/],
      ["FPS",/\bfps\b|first.?person shooter/],
      ["Tiro",/\bshooter\b|\btps\b|third.?person shooter/],
      ["Ação",/\baction\b|\bacao\b|hack.?and.?slash|beat.?em.?up/],
      ["Aventura",/\badventure\b|\baventura\b|exploration/],
      ["Estratégia",/\bstrategy\b|\bstrategic\b|\bestrategia\b|\brts\b|\b4x\b|tower.?defen[cs]e/],
      ["Corrida",/\bracing\b|\brace\b|\bcorrida\b|\bkart\b|\bdriving\b/],
      ["Esportes",/\bsports?\b|\besportes?\b|\bsoccer\b|\bfootball\b|\bbasketball\b|\btennis\b/],
      ["Simulação",/\bsimulation\b|\bsimulator\b|\bsim\b|\bsimulacao\b|\btycoon\b|\bmanagement\b/],
      ["Terror",/\bhorror\b|\bterror\b|survival horror|\bscary\b/],
      ["Puzzle",/\bpuzzle\b|word game|match.?3|\blogic\b/],
      ["Plataforma",/\bplatformer\b|platform game|metroidvania/],
      ["Cartas",/card game|\bcards\b|deck.?builder|trading card/],
      ["Música",/\brhythm\b|\bmusic\b/],
      ["Casual",/\bcasual\b|\bclicker\b|\bidle\b|hyper.?casual/],
      ["Sobrevivência",/\bsurvival\b|\bsobrevivencia\b/],
      ["Sandbox",/\bsandbox\b|\bsand box\b/],
      ["Roguelike",/\broguelike\b|\brogue-lite\b/],
      ["Indie",/\bindie\b/]
    ];
    return rules.filter(([,pattern])=>pattern.test(text)).map(([name])=>name);
  }
  function populateGenres(){
    const detected=[...new Set(state.offers.filter(o=>!isExpired(o)).flatMap(offerGenres))].filter(genre=>genre!=="Adultos").sort((a,b)=>a.localeCompare(b,"pt-BR"));
    // Adultos é uma categoria fixa: aparece mesmo quando ainda não há jogos 18+.
    const catalog=["Adultos",...detected];
    if(state.genre!=="all" && !catalog.includes(state.genre)) state.genre="all";
    const container=$("genreFilters"); container.replaceChildren();
    ["all",...catalog].forEach(genre=>{
      const button=document.createElement("button"); button.type="button"; button.className="filter-chip"+(state.genre===genre?" active":""); button.dataset.genre=genre; button.textContent=genre==="all"?"Todos":genre; button.setAttribute("aria-pressed",String(state.genre===genre)); container.appendChild(button);
    });
    $("genreSummary").textContent=state.genre==="all"?"Todos os gêneros":state.genre;
    $("genreTrigger").classList.toggle("has-selection",state.genre!=="all");
  }

  function expiry(offer){ const raw=clean(offer.fim || offer.end_date); if(!raw || raw.toLowerCase()==="n/a") return null; const d=new Date(raw.replace(" ","T")); return Number.isNaN(d.getTime()) ? null : d; }
  function isExpired(offer){ const d=expiry(offer); return d ? d.getTime() < Date.now() : false; }
  function isPermanentFree(offer){ return offer.gratuito_permanente === true || clean(offer.fonte).toLowerCase() === "itch.io"; }
  function isEndingSoon(offer){ const d=expiry(offer); if(!d) return false; const remaining=d.getTime()-Date.now(); return remaining>=0 && remaining<=7*24*60*60*1000; }
  function escapeText(value){ return clean(value); }
  function safeUrl(value){ try { const u=new URL(value, location.href); return ["http:","https:"].includes(u.protocol) ? u.href : ""; } catch (_) { return ""; } }
  function formatExpiry(offer){ const d=expiry(offer); if(!d) return "Prazo não informado"; return "Até " + d.toLocaleDateString("pt-BR",{day:"2-digit",month:"2-digit"}); }
  function updatePlatformSummary(){
    const total=platformCatalog.length, selected=state.platforms.size;
    $("platformSelectedCount").textContent=selected===total?"Todas":selected+" de "+total;
    $("platformSummary").textContent=selected===total?"Todas as plataformas":selected===0?"Nenhuma plataforma":selected+" plataforma(s) selecionada(s)";
    $("platformTrigger").classList.toggle("has-selection",selected!==total);
  }
  let platformCatalog=[];
  function populatePlatforms(){
    const previousCatalog=readKnownPlatforms();
    platformCatalog=[...new Set(state.offers.flatMap(platformList))].sort((a,b)=>a.localeCompare(b,"pt-BR"));
    if(state.platforms===null) state.platforms=new Set(platformCatalog);
    else {
      state.platforms=new Set([...state.platforms].filter(name=>platformCatalog.includes(name)));
      // Migra usuários antigos: seleciona plataformas dos jogos permanentemente grátis
      // para que os novos itens do itch.io não fiquem escondidos por filtros salvos.
      const newlyAvailable=previousCatalog===null
        ? state.offers.filter(isPermanentFree).flatMap(platformList)
        : platformCatalog.filter(name=>!previousCatalog.includes(name));
      newlyAvailable.forEach(name=>{ if(platformCatalog.includes(name)) state.platforms.add(name); });
    }
    try { localStorage.setItem("notgames-kiko-platform-catalog",JSON.stringify(platformCatalog)); } catch (_) {}
    persistPlatforms();
    const options=$("platformOptions"); options.innerHTML="";
    platformCatalog.forEach((name,index)=>{
      const label=document.createElement("label"); label.className="platform-option";
      const input=document.createElement("input"); input.type="checkbox"; input.value=name; input.checked=state.platforms.has(name); input.id="platform-option-"+index;
      input.addEventListener("change",()=>{ if(input.checked) state.platforms.add(name); else state.platforms.delete(name); persistPlatforms(); updatePlatformSummary(); render(); });
      const text=document.createElement("span"); text.textContent=name;
      label.append(input,text); options.appendChild(label);
    });
    $("platformCount").textContent=String(platformCatalog.length);
    updatePlatformSummary();
  }
  function offerText(o){return [o.titulo,o.title,o.descricao,o.description,o.genero,o.genre,o.tags,o.plataformas,o.platforms].flat().map(clean).join(" ").toLocaleLowerCase("pt-BR");}
  function hasFeature(o,name){
    const explicit=o[name]??o[{multiplayer:"multijogador",coop:"cooperativo",online:"online"}[name]];
    if(explicit===true||["sim","yes","true"].includes(clean(explicit).toLowerCase()))return true;
    const patterns={multiplayer:/\b(multiplayer|multijogador|pvp|mmo|mmorpg)\b/,coop:/\b(co-?op|cooperativo|cooperative|local co-op)\b/,online:/\b(online|mmo|mmorpg|multiplayer|pvp)\b/};
    return patterns[name].test(offerText(o));
  }
  function ageRating(o){const raw=clean(o.classificacao||o.classificacao_etaria||o.age_rating||o.idade);const match=raw.match(/(18|16|14|12|10|7|6|3)\s*\+?/);if(match)return Number(match[1]);return offerGenres(o).includes("Adultos")||/\b(nsfw|adults only|18\s*\+)\b/i.test(offerText(o))?18:null;}
  function openGameDetail(o,changeUrl=true){
    const page=$("gameDetailPage"),root=$("gameDetailContent"),title=clean(o.titulo||o.title||"Jogo");
    const gallery=document.createElement("div");gallery.className="detail-gallery";
    const imageValues=[o.imagem||o.image,...(Array.isArray(o.screenshots)?o.screenshots:[]),...(Array.isArray(o.imagens)?o.imagens:[]),...(Array.isArray(o.images)?o.images:[]),...(Array.isArray(o.galeria)?o.galeria:[])];
    const galleryImages=[...new Set(imageValues.map(item=>safeUrl(typeof item==="string"?item:(item?.url||item?.src||item?.path_full||item?.path_thumbnail))).filter(Boolean))];
    const hero=document.createElement("img");hero.className="detail-cover";hero.alt="Imagem de "+title;hero.loading="eager";hero.decoding="async";
    if(galleryImages.length){hero.src=galleryImages[0];}else{hero.hidden=true;gallery.classList.add("detail-gallery-empty");}
    gallery.append(hero);
    if(galleryImages.length>1){
      const thumbs=document.createElement("div");thumbs.className="detail-thumbnails";thumbs.setAttribute("aria-label","Imagens do jogo");
      galleryImages.forEach((src,index)=>{const button=document.createElement("button");button.type="button";button.className="detail-thumbnail"+(index===0?" active":"");button.setAttribute("aria-label","Mostrar imagem "+(index+1));const thumb=document.createElement("img");thumb.src=src;thumb.alt="";thumb.loading="lazy";thumb.decoding="async";button.append(thumb);button.addEventListener("click",()=>{hero.src=src;thumbs.querySelectorAll(".detail-thumbnail").forEach(item=>item.classList.remove("active"));button.classList.add("active");});thumbs.append(button);});
      gallery.append(thumbs);
    }else{
      const note=document.createElement("p");note.className="detail-gallery-note";note.textContent=galleryImages.length?"A fonte disponibilizou apenas a imagem de capa.":"A fonte ainda não disponibilizou imagens para este jogo.";gallery.append(note);
    }
    const body=document.createElement("div");body.className="detail-body";
    const eyebrow=document.createElement("p");eyebrow.className="eyebrow";eyebrow.textContent=(o.fonte||"Oferta")+" · "+(isPermanentFree(o)?"GRÁTIS PERMANENTEMENTE":"OFERTA GRÁTIS");
    const heading=document.createElement("h1");heading.textContent=title;
    const desc=document.createElement("p");desc.className="detail-description";desc.textContent=clean(o.descricao||o.description||o.short_description||o.resumo||"A fonte não forneceu uma descrição detalhada. Consulte a página oficial para conhecer a história e a jogabilidade.");
    const facts=document.createElement("dl");facts.className="detail-facts";
    const formatValue=value=>Array.isArray(value)?value.filter(Boolean).join(", "):clean(value);
    const rows=[["Plataforma",platformList(o).join(", ")||"Não informada"],["Gênero",formatValue(o.genero||o.genre||o.generos)||offerGenres(o).join(", ")||"Não informado"],["Classificação",ageRating(o)?ageRating(o)+"+":"Não informada"],["Desenvolvedora",formatValue(o.desenvolvedores||o.developers)||""],["Publicadora",formatValue(o.publicadoras||o.publishers)||""],["Lançamento",formatValue(o.lancamento||o.release_date)||""],["Idiomas",formatValue(o.idiomas||o.languages)||""],["Preço original",clean(o.valor||o.original_price)||"Não informado"],["Encerra",expiry(o)?expiry(o).toLocaleString("pt-BR"):"Sem prazo informado"],["Modo",hasFeature(o,"multiplayer")?(hasFeature(o,"coop")?"Multiplayer / cooperativo":"Multiplayer"):hasFeature(o,"coop")?"Cooperativo":"Não informado"],["Fonte",clean(o.fonte)||"Não informada"]];
    rows.filter(([,value])=>value).forEach(([label,value])=>{const box=document.createElement("div"),dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=label;dd.textContent=value;box.append(dt,dd);facts.append(box);});
    const tags=[...(Array.isArray(o.tags)?o.tags:[]),...(Array.isArray(o.categorias)?o.categorias.map(item=>typeof item==="string"?item:item?.description):[])].map(clean).filter(Boolean);
    let tagSection=null;
    if(tags.length){tagSection=document.createElement("div");tagSection.className="detail-tags";const tagTitle=document.createElement("h2");tagTitle.textContent="Categorias e recursos";const tagList=document.createElement("div");tagList.className="detail-tag-list";[...new Set(tags)].slice(0,14).forEach(value=>{const chip=document.createElement("span");chip.textContent=value;tagList.append(chip);});tagSection.append(tagTitle,tagList);}
    const actions=document.createElement("div");actions.className="detail-actions";const link=document.createElement("a");link.className="claim-button";link.href=safeUrl(o.link)||"#";link.target="_blank";link.rel="noopener noreferrer";link.textContent="ABRIR OFERTA OFICIAL ↗";
    const save=document.createElement("button");save.type="button";save.className="text-button";save.textContent=state.saved.has(offerId(o))?"♥ Salvo":"♡ Salvar";save.addEventListener("click",()=>{toggleSaved(o);save.textContent=state.saved.has(offerId(o))?"♥ Salvo":"♡ Salvar";});
    const share=document.createElement("button");share.type="button";share.className="text-button";share.textContent="↗ Compartilhar";share.addEventListener("click",async()=>{const shareUrl=location.href;try{if(navigator.share){await navigator.share({title:title+" | NotGames Kiko",url:shareUrl});}else if(navigator.clipboard&&navigator.clipboard.writeText){await navigator.clipboard.writeText(shareUrl);share.textContent="✓ Link copiado";}else{window.prompt("Copie o link deste jogo:",shareUrl);}}catch(error){if(error.name!=="AbortError")share.textContent="Não foi possível compartilhar";}});
    actions.append(link,save,share);
    const aboutTitle=document.createElement("h2");aboutTitle.className="detail-section-title";aboutTitle.textContent="Sobre o jogo";
    body.append(eyebrow,heading,aboutTitle,desc,facts);if(tagSection)body.append(tagSection);body.append(actions);
    root.replaceChildren(gallery,body);document.title=title+" | NotGames Kiko";
    const descriptionMeta=document.querySelector('meta[name="description"]');if(descriptionMeta)descriptionMeta.content=title+" — confira imagens, informações e oferta grátis no NotGames Kiko.";
    document.querySelector(".catalog:not(.mobile-catalog)").hidden=true;
    $("mobileRewardGrid").closest(".catalog").hidden=true;
    page.hidden=false;
    if(changeUrl){const url=new URL(location.href);url.searchParams.set("jogo",offerId(o));history.pushState({game:offerId(o)},"",url);}window.scrollTo({top:0,behavior:"smooth"});
  }
  function closeGameDetail(changeUrl=true){$("gameDetailPage").hidden=true;document.title="NotGames Kiko — Ofertas grátis";const descriptionMeta=document.querySelector('meta[name="description"]');if(descriptionMeta)descriptionMeta.content="Centralize jogos, DLCs e conteúdos temporariamente gratuitos.";document.querySelector(".catalog:not(.mobile-catalog)").hidden=false;$("mobileRewardGrid").closest(".catalog").hidden=false;if(changeUrl){const url=new URL(location.href);url.searchParams.delete("jogo");history.pushState({},"",url);}}
  function restoreGameFromUrl(){const id=new URL(location.href).searchParams.get("jogo");if(id){const offer=state.offers.find(o=>offerId(o)===id);if(offer)openGameDetail(offer,false);}}
  function makeCard(offer){
    const card=document.createElement("article"); card.className="offer-card";
    const cover=document.createElement("div"); cover.className="cover";
    const imageUrl=safeUrl(offer.imagem || offer.image);
    if(imageUrl){
      const img=document.createElement("img");
      img.alt="";
      img.loading="lazy";
      img.decoding="async";
      let triedProxy=false;
      img.addEventListener("error",()=>{
        if(!triedProxy){
          triedProxy=true;
          img.src="https://images.weserv.nl/?url="+encodeURIComponent(imageUrl)+"&w=640&h=360&fit=cover&output=webp";
          return;
        }
        img.remove();
        cover.classList.add("image-unavailable");
      });
      img.src=imageUrl;
      cover.appendChild(img);
    } else {
      cover.classList.add("image-unavailable");
    }
    const label=document.createElement("span"); label.className="type-label"; label.textContent=({game:"JOGO",loot:"ITEM / DLC",beta:"BETA"})[normalizedType(offer)]; cover.appendChild(label);
    const save=document.createElement("button"); save.type="button"; save.className="save-button"+(state.saved.has(offerId(offer))?" saved":""); save.textContent=state.saved.has(offerId(offer))?"♥":"♡"; save.setAttribute("aria-label",state.saved.has(offerId(offer))?"Remover dos salvos":"Salvar oferta"); save.addEventListener("click",()=>toggleSaved(offer)); cover.appendChild(save);
    const content=document.createElement("div"); content.className="offer-content";
    const platform=document.createElement("div"); platform.className="platform-name"; platform.textContent=platformList(offer).join(" · ") || "Plataforma não informada";
    const source=document.createElement("div"); source.className="source-name"; source.textContent=offer.fonte ? "Fonte: "+offer.fonte : "";
    const title=document.createElement("h3"); title.textContent=escapeText(offer.titulo || offer.title || "Oferta grátis");
    const meta=document.createElement("div"); meta.className="offer-meta";
    const end=document.createElement("span"); end.textContent=formatExpiry(offer);
    const price=document.createElement("span"); price.className="price-line"; const original=clean(offer.valor || offer.original_price); price.textContent=original && original!=="N/A" ? original+" → GRÁTIS" : "GRÁTIS";
    meta.append(end,price);
    const link=safeUrl(offer.link || offer.url); const action=document.createElement("a"); action.className="claim-button"; action.textContent="RESGATAR OFERTA ↗"; action.href=link || "#"; action.target="_blank"; action.rel="noopener noreferrer"; if(!link){action.setAttribute("aria-disabled","true");action.style.opacity=".5";action.addEventListener("click",e=>e.preventDefault());}
    const details=document.createElement("button"); details.type="button"; details.className="details-button"; details.textContent="VER DETALHES"; details.addEventListener("click",()=>openGameDetail(offer));
    content.append(platform,source,title,meta,details,action); card.append(cover,content); return card;
  }
  function publishedTime(offer){
    const raw=clean(offer.publicado || offer.published_at || offer.created_at);
    if(!raw) return 0;
    const time=Date.parse(raw);
    return Number.isNaN(time) ? 0 : time;
  }
  function visibleOffers(){
    return state.offers.filter(o=>{
      if(isExpired(o)) return false;
      if(state.type==="saved" && !state.saved.has(offerId(o))) return false;
      if(state.genre!=="all" && !offerGenres(o).includes(state.genre)) return false;
      if(["game","loot","beta"].includes(state.type) && normalizedType(o)!==state.type) return false;
      if(state.offerKind==="permanent" && !isPermanentFree(o)) return false;
      if(state.offerKind!=="permanent" && state.type!=="saved" && state.genre!=="Adultos" && isPermanentFree(o)) return false;
      if(state.offerKind==="ending" && !isEndingSoon(o)) return false;
      if(state.extraFilters && state.extraFilters.multiplayer && !hasFeature(o,"multiplayer")) return false;
      if(state.extraFilters && state.extraFilters.coop && !hasFeature(o,"coop")) return false;
      if(state.extraFilters && state.extraFilters.online && !hasFeature(o,"online")) return false;
      if(state.extraFilters && state.extraFilters.age==="18" && ageRating(o)<18) return false;
      if(state.extraFilters && state.extraFilters.age==="under18" && !(ageRating(o)>0 && ageRating(o)<18)) return false;
      const offerPlatforms=platformList(o);
      if(state.platforms.size < platformCatalog.length && !offerPlatforms.some(name=>state.platforms.has(name))) return false;
      const hay=[o.titulo,o.title,o.plataformas,o.platforms,o.tipo,o.type,o.fonte,o.descricao,o.description,o.genero,o.genre,o.categoria].join(" ").toLocaleLowerCase("pt-BR");
      return !state.query || hay.includes(state.query);
    }).sort((a,b)=>publishedTime(b)-publishedTime(a));
  }
  function renderPagination(totalItems){
    const nav=$("offerPagination"); if(!nav) return;
    const pages=Math.ceil(totalItems/state.pageSize);
    nav.replaceChildren();
    nav.hidden=pages<=1;
    if(pages<=1) return;
    const addButton=(label,page,disabled=false,active=false)=>{
      const button=document.createElement("button"); button.type="button"; button.className="page-button"+(active?" active":""); button.textContent=label; button.disabled=disabled; button.setAttribute("aria-label",/^\\d+$/.test(label)?"Página "+label:label); if(active)button.setAttribute("aria-current","page"); button.dataset.page=String(page); nav.appendChild(button);
    };
    addButton("‹ Anterior",state.currentPage-1,state.currentPage===1);
    const start=Math.max(1,Math.min(state.currentPage-2,pages-4));
    const end=Math.min(pages,start+4);
    if(start>1){addButton("1",1,false,state.currentPage===1);if(start>2){const dots=document.createElement("span");dots.className="page-ellipsis";dots.textContent="…";nav.appendChild(dots);}}
    for(let page=start;page<=end;page++) addButton(String(page),page,false,page===state.currentPage);
    if(end<pages){if(end<pages-1){const dots=document.createElement("span");dots.className="page-ellipsis";dots.textContent="…";nav.appendChild(dots);}addButton(String(pages),pages,false,state.currentPage===pages);}
    addButton("Próxima ›",state.currentPage+1,state.currentPage===pages);
  }
  function render(){
    const grid=$("offerGrid"); grid.innerHTML=""; renderGridLayout();
    const items=visibleOffers();
    const signature=[state.type,state.genre,state.offerKind,state.query,[...state.platforms].sort().join(","),JSON.stringify(state.extraFilters),items.map(offerId).join("|")].join("::");
    if(signature!==state.pageSignature){state.currentPage=1;state.pageSignature=signature;}
    const totalPages=Math.max(1,Math.ceil(items.length/state.pageSize));
    state.currentPage=Math.min(state.currentPage,totalPages);
    const start=(state.currentPage-1)*state.pageSize;
    const pageItems=items.slice(start,start+state.pageSize);
    $("totalCount").textContent=String(state.offers.filter(o=>!isExpired(o)).length); $("savedCount").textContent=String(state.saved.size); $("resultCount").textContent=items.length+" resultado(s) · página "+state.currentPage+" de "+totalPages;
    pageItems.forEach(o=>grid.appendChild(makeCard(o)));
    renderPagination(items.length);
    
    $("emptyState").hidden=items.length!==0; grid.hidden=items.length===0; $("errorState").hidden=true;
  }
  function toggleSaved(offer){ const id=offerId(offer); if(state.saved.has(id)) state.saved.delete(id); else state.saved.add(id); persistSaved(); render(); }
  let offersLoading=false;
  async function loadOffers(){
    if(offersLoading) return;
    offersLoading=true;
    const controller=new AbortController();
    const timeout=window.setTimeout(()=>controller.abort(),20000);
    const status=$("statusText"), grid=$("offerGrid"); $("errorState").hidden=true; $("emptyState").hidden=true; grid.hidden=false; grid.innerHTML='<div class="loading-card"><span class="spinner"></span><p>Procurando oportunidades gratuitas…</p></div>'; status.textContent="Atualizando ofertas…";
    try{
      const response=await fetch(DATA_URL+"?v="+Date.now(),{cache:"no-store",signal:controller.signal});
      if(!response.ok) throw new Error("Servidor respondeu "+response.status);
      const payload=await response.json(); const rows=Array.isArray(payload)?payload:(payload.jogos || payload.offers || []);
      if(!Array.isArray(rows)) throw new Error("Formato de dados inesperado");
      state.offers=rows.filter(o=>o && typeof o==="object");
      populatePlatforms(); populateGenres(); render(); restoreGameFromUrl();
      const updated=payload.atualizado || payload.updated_at;
      const when=updated?new Date(updated):null;
      const whenText=when && !Number.isNaN(when.getTime()) ? when.toLocaleString("pt-BR") : "horário não informado";
      status.textContent=state.offers.length+" oferta(s) recebida(s) · atualização: "+whenText;
      $("updatedAt").textContent="Última atualização: "+whenText;
    }catch(error){
      status.textContent="Não foi possível atualizar";
      grid.hidden=true; $("errorState").hidden=false;
      const detail=controller.signal.aborted?"A resposta demorou mais de 20 segundos. Tente novamente.":error.message;
      $("errorMessage").textContent="Detalhe: "+detail+" Verifique a conexão e tente novamente.";
    }finally{
      window.clearTimeout(timeout);
      offersLoading=false;
    }
  }
  $("searchInput").addEventListener("input",e=>{state.query=e.target.value.trim().toLocaleLowerCase("pt-BR");render();});
  $("offerPagination").addEventListener("click",event=>{
    const button=event.target.closest("button[data-page]"); if(!button||button.disabled)return;
    const page=Number(button.dataset.page); if(!Number.isInteger(page)||page<1)return;
    state.currentPage=page;
    state.pageSignature=[state.type,state.genre,state.offerKind,state.query,[...state.platforms].sort().join(","),JSON.stringify(state.extraFilters),visibleOffers().map(offerId).join("|")].join("::");
    render();
    $("offerGrid").scrollIntoView({behavior:"smooth",block:"start"});
  });
  $("extraFilters").addEventListener("change",event=>{const input=event.target;if(input.matches("[data-extra]"))state.extraFilters[input.dataset.extra]=input.checked;if(input.id==="ageFilter")state.extraFilters.age=input.value;render();});
  $("detailBack").addEventListener("click",()=>closeGameDetail());
  window.addEventListener("popstate",()=>{const id=new URL(location.href).searchParams.get("jogo");if(!id)closeGameDetail(false);else{const offer=state.offers.find(o=>offerId(o)===id);if(offer)openGameDetail(offer,false);}});
  $("platformTrigger").addEventListener("click",()=>{
    const panel=$("platformPanel"), opening=panel.hidden;
    panel.hidden=!opening; $("platformTrigger").setAttribute("aria-expanded",String(opening));
  });
  $("selectAllPlatforms").addEventListener("click",()=>{
    state.platforms=new Set(platformCatalog); $("platformOptions").querySelectorAll('input[type="checkbox"]').forEach(input=>input.checked=true);
    persistPlatforms(); updatePlatformSummary(); render();
  });
  $("clearPlatforms").addEventListener("click",()=>{
    state.platforms.clear(); $("platformOptions").querySelectorAll('input[type="checkbox"]').forEach(input=>input.checked=false);
    persistPlatforms(); updatePlatformSummary(); render();
  });
  document.addEventListener("click",event=>{
    const picker=$("platformPicker"), genrePicker=$("genrePicker");
    if(!picker.contains(event.target)){ $("platformPanel").hidden=true; $("platformTrigger").setAttribute("aria-expanded","false"); }
    if(!genrePicker.contains(event.target)){ $("genrePanel").hidden=true; $("genreTrigger").setAttribute("aria-expanded","false"); }
  });
  document.addEventListener("keydown",event=>{
    if(event.key==="Escape"){ $("platformPanel").hidden=true; $("platformTrigger").setAttribute("aria-expanded","false"); $("genrePanel").hidden=true; $("genreTrigger").setAttribute("aria-expanded","false"); }
  });
  $("typeFilters").addEventListener("click",e=>{const button=e.target.closest("button[data-type]");if(!button)return;state.type=button.dataset.type;document.querySelectorAll("#typeFilters .filter-chip").forEach(b=>b.classList.toggle("active",b===button));render();});
  $("genreTrigger").addEventListener("click",()=>{
    const panel=$("genrePanel"), opening=panel.hidden;
    panel.hidden=!opening; $("genreTrigger").setAttribute("aria-expanded",String(opening));
    $("platformPanel").hidden=true; $("platformTrigger").setAttribute("aria-expanded","false");
  });
  $("genreFilters").addEventListener("click",e=>{
    const button=e.target.closest("button[data-genre]"); if(!button)return;
    state.genre=button.dataset.genre; populateGenres(); render();
    $("genrePanel").hidden=true; $("genreTrigger").setAttribute("aria-expanded","false");
  });
  $("genrePicker").addEventListener("click",e=>e.stopPropagation());
  $("offerKindFilters").addEventListener("click",e=>{const button=e.target.closest("button[data-kind]");if(!button)return;state.offerKind=button.dataset.kind;document.querySelectorAll("#offerKindFilters .filter-chip").forEach(b=>b.classList.toggle("active",b===button));render();});
  $("refreshButton").addEventListener("click",loadOffers); $("retryButton").addEventListener("click",loadOffers);
  $("clearFilters").addEventListener("click",()=>{
    state.type="all"; state.genre="all"; state.offerKind="all"; state.platforms=new Set(platformCatalog); state.query=""; state.extraFilters={multiplayer:false,coop:false,online:false,age:"all"}; $("extraFilters").querySelectorAll("input[data-extra]").forEach(input=>input.checked=false); $("ageFilter").value="all"; $("searchInput").value="";
    $("platformOptions").querySelectorAll('input[type="checkbox"]').forEach(input=>input.checked=true);
    persistPlatforms(); updatePlatformSummary();
    document.querySelectorAll("#typeFilters .filter-chip").forEach(b=>b.classList.toggle("active",b.dataset.type==="all")); document.querySelectorAll("#genreFilters .filter-chip").forEach(b=>b.classList.toggle("active",b.dataset.genre==="all")); document.querySelectorAll("#offerKindFilters .filter-chip").forEach(b=>b.classList.toggle("active",b.dataset.kind==="all")); render();
  });
  document.addEventListener("keydown",e=>{if(e.key==="/" && !["INPUT","TEXTAREA"].includes(document.activeElement.tagName)){e.preventDefault();$("searchInput").focus();}});
  document.addEventListener("visibilitychange",()=>{if(!document.hidden)loadOffers();});
  let installPrompt = null;
  const installButton = $("installButton");
  const installHelp = $("installHelp");
  const installHelpText = $("installHelpText");
  function showInstallHelp(message){
    installHelpText.textContent = message;
    installHelp.hidden = false;
  }
  installButton.addEventListener("click", async () => {
    if (installPrompt) {
      installPrompt.prompt();
      await installPrompt.userChoice;
      installPrompt = null;
      installButton.hidden = true;
      return;
    }
    const isIOS = /iphone|ipad|ipod/i.test(navigator.userAgent);
    const isSafari = /^((?!chrome|android).)*safari/i.test(navigator.userAgent);
    if (isIOS && isSafari) {
      showInstallHelp("No Safari do iPhone: toque no botão Compartilhar (quadrado com seta para cima), role a lista e escolha “Adicionar à Tela de Início”. Depois toque em “Adicionar”.");
    } else {
      showInstallHelp("Para instalar: abra o menu do navegador e procure “Instalar NotGames Kiko”, “Instalar aplicativo” ou “Adicionar à tela inicial”. Se essa opção não aparecer, continue usando pelo navegador.");
    }
  });
  $("closeInstallHelp").addEventListener("click", () => { installHelp.hidden = true; });
  window.addEventListener("beforeinstallprompt", event => {
    event.preventDefault();
    installPrompt = event;
  });
  window.addEventListener("appinstalled", () => {
    installButton.hidden = true;
    installHelp.hidden = true;
  });
  if ("serviceWorker" in navigator && location.protocol === "https:") {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("./sw.js").catch(() => {});
    });
  }
  let mobileRewardsAll=[];
  let mobileCategory="Tudo";
  function renderMobileRewards(){
    const grid=$("mobileRewardGrid"), status=$("mobileRewardStatus"), filters=$("mobileRewardFilters");
    if(!grid || !status || !filters) return;
    const categories=["Tudo",...new Set(mobileRewardsAll.map(item=>clean(item.categoria)||"Outros").sort((a,b)=>a.localeCompare(b,"pt-BR")))];
    filters.replaceChildren();
    categories.forEach(category=>{
      const button=document.createElement("button");
      button.type="button";
      button.className="filter-chip"+(mobileCategory===category?" active":"");
      button.dataset.mobileCategory=category;
      button.textContent=category;
      button.setAttribute("aria-pressed",String(mobileCategory===category));
      filters.appendChild(button);
    });
    const shown=mobileCategory==="Tudo"?mobileRewardsAll:mobileRewardsAll.filter(item=>(clean(item.categoria)||"Outros")===mobileCategory);
    grid.replaceChildren();
    shown.forEach(item=>{
      const card=document.createElement("article"); card.className="offer-card mobile-reward-card";
      const cover=document.createElement("div"); cover.className="mobile-reward-cover";
      const icon=document.createElement("span"); icon.textContent=item.categoria==="Gemas"?"💎":item.categoria==="Caixa"?"🎁":item.categoria==="Drop"?"✨":"🎮"; cover.appendChild(icon);
      const tag=document.createElement("span"); tag.className="type-label"; tag.textContent=item.categoria || "RESGATE"; cover.appendChild(tag);
      const content=document.createElement("div"); content.className="offer-content";
      const game=document.createElement("div"); game.className="platform-name"; game.textContent=item.jogo+" · MOBILE";
      const title=document.createElement("h3"); title.textContent=item.item || "Recompensa grátis";
      const detail=document.createElement("p"); detail.className="mobile-reward-detail"; detail.textContent=item.detalhe || "Confira as condições no resgate oficial.";
      const meta=document.createElement("div"); meta.className="offer-meta";
      const validity=document.createElement("span"); validity.textContent=item.validade?"Até "+new Date(item.validade+"T12:00:00").toLocaleDateString("pt-BR"):"Sem prazo informado";
      const statusLabel=document.createElement("span"); statusLabel.className="price-line"; statusLabel.textContent=item.status==="Diário"?"MUDA TODO DIA":"GRÁTIS";
      meta.append(validity,statusLabel);
      const link=document.createElement("a"); link.className="claim-button"; link.textContent="RESGATAR ↗"; link.href=item.link; link.target="_blank"; link.rel="noopener noreferrer";
      content.append(game,title,detail,meta,link); card.append(cover,content); grid.appendChild(card);
    });
    status.textContent=shown.length+" de "+mobileRewardsAll.length+" recompensa(s) · confira a disponibilidade no jogo";
    if(!shown.length) grid.innerHTML='<div class="loading-card"><p>Nenhum resgate nesta categoria no momento.</p></div>';
  }
  let mobileRewardsLoading=false;
  async function loadMobileRewards(){
    const grid=$("mobileRewardGrid"), status=$("mobileRewardStatus");
    if(!grid || !status || mobileRewardsLoading) return;
    mobileRewardsLoading=true;
    const controller=new AbortController();
    const timeout=window.setTimeout(()=>controller.abort(),15000);
    try{
      const response=await fetch("resgates_mobile.json?v="+Date.now(),{cache:"no-store",signal:controller.signal});
      if(!response.ok) throw new Error("Servidor respondeu "+response.status);
      const payload=await response.json();
      if(!Array.isArray(payload.recompensas)) throw new Error("Catálogo mobile inválido");
      const now=Date.now();
      mobileRewardsAll=payload.recompensas.filter(item=>{
        if(!item || typeof item!=="object" || !item.link) return false;
        if(!/^https:\/\/(store\.supercell\.com|link\.brawlstars\.com)\//i.test(item.link)) return false;
        if(!item.validade) return true;
        const expiryDate=new Date(item.validade+"T23:59:59");
        return !Number.isNaN(expiryDate.getTime()) && expiryDate.getTime()>=now;
      });
      if(mobileCategory!=="Tudo" && !mobileRewardsAll.some(item=>(clean(item.categoria)||"Outros")===mobileCategory)) mobileCategory="Tudo";
      renderMobileRewards();
    }catch(error){
      grid.innerHTML='<div class="loading-card"><p>Não foi possível carregar os resgates mobile.</p></div>';
      status.textContent=controller.signal.aborted?"Tempo limite ao atualizar resgates mobile":"Falha ao atualizar resgates mobile";
    }finally{
      window.clearTimeout(timeout);
      mobileRewardsLoading=false;
    }
  }
  $("mobileRewardFilters").addEventListener("click",event=>{
    const button=event.target.closest("button[data-mobile-category]");
    if(!button) return;
    mobileCategory=button.dataset.mobileCategory;
    renderMobileRewards();
  });
  loadOffers(); loadMobileRewards(); window.setInterval(loadOffers,5*60*1000); window.setInterval(loadMobileRewards,5*60*1000);
})();