// Photoshop ExtendScript (JSX) Card Face Generator for ArtificialCard
// Processes raw artworks in assets/textures/cards_raw/ into unified 512x768 PNG card faces
// under assets/textures/cards/<cardId>.png via Photoshop MCP or File > Scripts > Browse.

var W = 512, H = 768;
var RAW_DIR = "C:/Users/JackMyth/Documents/Projects/ArtificialCard/assets/textures/cards_raw/";
var OUT_DIR = "C:/Users/JackMyth/Documents/Projects/ArtificialCard/assets/textures/cards/";

var PALETTES = {
    white:  { bg:[20,26,38], aura:[150,185,230], core:[220,235,255], accent:[205,220,242], sub:[185,210,240], badgeBg:[18,26,42] },
    green:  { bg:[8,26,20],  aura:[38,195,125],  core:[120,255,190], accent:[72,235,155],  sub:[135,245,190], badgeBg:[10,34,24] },
    blue:   { bg:[8,18,38],  aura:[40,145,245],  core:[120,215,255], accent:[75,188,255],  sub:[135,215,255], badgeBg:[10,26,52] },
    purple: { bg:[22,10,38], aura:[165,65,240],  core:[218,140,255], accent:[198,108,255], sub:[220,160,255], badgeBg:[32,12,50] },
    gold:   { bg:[28,20,8],  aura:[235,172,38],  core:[255,224,128], accent:[250,204,72],  sub:[255,222,130], badgeBg:[42,28,8]  },
    red:    { bg:[24,8,15],  aura:[215,45,70],   core:[255,130,115], accent:[255,84,90],   sub:[255,146,150], badgeBg:[40,10,16] },
    black:  { bg:[14,6,24],  aura:[140,55,230],  core:[215,130,255], accent:[185,95,255],  sub:[215,155,255], badgeBg:[22,10,36] }
};

var BATCH_1 = [
    { id:"hero_chatgpt",   file:"hero_chatgpt.webp",   mode:"hero_cutout",         rarity:"red",    cost:"5", badge:"HP 23", title:"ChatGPT",         sub:"CORE HERO  ·  多模态先驱" },
    { id:"hero_claude",    file:"hero_claude.webp",    mode:"hero_cutout",         rarity:"red",    cost:"5", badge:"HP 25", title:"Claude",          sub:"CORE HERO  ·  宪章守护" },
    { id:"hero_gemini",    file:"hero_gemini.webp",    mode:"hero_cutout",         rarity:"red",    cost:"5", badge:"HP 21", title:"Gemini",          sub:"CORE HERO  ·  双子星共鸣" },
    { id:"hero_deepseek",  file:"hero_deepseek.webp",  mode:"hero_cutout",         rarity:"gold",   cost:"4", badge:"HP 18", title:"DeepSeek",        sub:"CORE HERO  ·  深度思考 R1" },
    { id:"hero_kimi",      file:"hero_kimi.webp",      mode:"hero_cutout",         rarity:"gold",   cost:"4", badge:"HP 17", title:"Kimi",            sub:"CORE HERO  ·  超长上下文" },
    { id:"hero_qwen",      file:"hero_qwen.webp",      mode:"hero_cutout",         rarity:"gold",   cost:"4", badge:"HP 19", title:"Qwen",            sub:"CORE HERO  ·  全尺寸开源" },
    { id:"hero_grok",      file:"hero_grok.webp",      mode:"hero_cutout",         rarity:"gold",   cost:"4", badge:"HP 16", title:"Grok",            sub:"CORE HERO  ·  无审查直球" },
    { id:"hero_perplexity",file:"hero_perplexity.webp",mode:"hero_cutout",         rarity:"purple", cost:"3", badge:"HP 14", title:"Perplexity",      sub:"CORE HERO  ·  实时检索" },
    { id:"hero_llama",     file:"hero_llama.webp",     mode:"hero_cutout",         rarity:"purple", cost:"3", badge:"HP 16", title:"Llama",           sub:"CORE HERO  ·  社区微调" },
    { id:"agent_codex",    file:"agent_codex.webp",    mode:"hero_cutout_left3rd", rarity:"gold",   cost:"4", badge:"HP 18", title:"Codex",           sub:"AGENT HERO  ·  云端沙盒" },

    { id:"event_hundred_models",   file:"event_hundred_models.webp",   mode:"event_cinema",     rarity:"blue",   cost:"3", badge:"EVENT", title:"百模大战",         sub:"大事件  ·  群雄逐鹿" },
    { id:"event_h100_shortage",    file:"event_h100_shortage.png",     mode:"event_cinema",     rarity:"purple", cost:"3", badge:"EVENT", title:"算力卡荒 (H100)",  sub:"大事件  ·  一卡难求" },
    { id:"event_transformer_paper",file:"event_transformer_paper.png", mode:"event_blueprint",  rarity:"red",    cost:"4", badge:"EVENT", title:"Transformer 论文", sub:"大事件  ·  Attention Is All You Need" },
    { id:"event_deepseek_r1",      file:"event_deepseek_r1.webp",      mode:"event_cover",      rarity:"gold",   cost:"2", badge:"EVENT", title:"DeepSeek-R1",      sub:"大事件  ·  低算力开源震撼" },
    { id:"event_openai_drama",     file:"event_openai_drama.jpg",      mode:"event_cover_tint", rarity:"purple", cost:"2", badge:"EVENT", title:"OpenAI 宫斗夜",    sub:"大事件  ·  董事会闪电政变" },
    { id:"event_anthropic_ipo",    file:"event_anthropic_ipo.jpg",     mode:"event_cover_tint", rarity:"gold",   cost:"3", badge:"EVENT", title:"Anthropic 上市",   sub:"大事件  ·  资本护城河" }
];

function makeRGB(r, g, b) {
    var c = new SolidColor();
    c.rgb.red = r; c.rgb.green = g; c.rgb.blue = b;
    return c;
}

function magicWandAt(x, y, tolerance, addToSel) {
    var idAction = addToSel ? charIDToTypeID("AddT") : charIDToTypeID("setd");
    var desc = new ActionDescriptor();
    var ref = new ActionReference();
    ref.putProperty(charIDToTypeID("Chnl"), charIDToTypeID("fsel"));
    desc.putReference(charIDToTypeID("null"), ref);
    var pt = new ActionDescriptor();
    pt.putUnitDouble(charIDToTypeID("Hrzn"), charIDToTypeID("#Pxl"), x);
    pt.putUnitDouble(charIDToTypeID("Vrtc"), charIDToTypeID("#Pxl"), y);
    desc.putObject(charIDToTypeID("T   "), charIDToTypeID("Pnt "), pt);
    desc.putInteger(charIDToTypeID("Tlrn"), tolerance);
    desc.putBoolean(charIDToTypeID("AntA"), true);
    desc.putBoolean(charIDToTypeID("Cntg"), true);
    executeAction(idAction, desc, DialogModes.NO);
}

function fillRect(doc, x1, y1, x2, y2, rgb, opacity, name) {
    var lyr = doc.artLayers.add();
    lyr.name = name || "Rect";
    doc.selection.select([[x1, y1], [x2, y1], [x2, y2], [x1, y2]]);
    doc.selection.fill(makeRGB(rgb[0], rgb[1], rgb[2]));
    doc.selection.deselect();
    lyr.opacity = opacity;
    return lyr;
}

function addSoftGlow(doc, cx, cy, rad, rgb, opacity, name) {
    var lyr = doc.artLayers.add();
    lyr.name = name || "Glow";
    var desc = new ActionDescriptor();
    var ref = new ActionReference();
    ref.putProperty(charIDToTypeID("Chnl"), charIDToTypeID("fsel"));
    desc.putReference(charIDToTypeID("null"), ref);
    var ell = new ActionDescriptor();
    ell.putUnitDouble(charIDToTypeID("Top "), charIDToTypeID("#Pxl"), cy - rad);
    ell.putUnitDouble(charIDToTypeID("Left"), charIDToTypeID("#Pxl"), cx - rad);
    ell.putUnitDouble(charIDToTypeID("Btom"), charIDToTypeID("#Pxl"), cy + rad);
    ell.putUnitDouble(charIDToTypeID("Rght"), charIDToTypeID("#Pxl"), cx + rad);
    desc.putObject(charIDToTypeID("T   "), charIDToTypeID("Elps"), ell);
    desc.putBoolean(charIDToTypeID("AntA"), true);
    executeAction(charIDToTypeID("setd"), desc, DialogModes.NO);
    doc.selection.fill(makeRGB(rgb[0], rgb[1], rgb[2]));
    doc.selection.deselect();
    lyr.applyGaussianBlur(rad * 0.45);
    lyr.opacity = opacity;
    return lyr;
}

function addText(doc, content, x, y, sizePt, rgb, fontPS, align, name) {
    var lyr = doc.artLayers.add();
    lyr.kind = LayerKind.TEXT;
    lyr.name = name || "Text";
    var ti = lyr.textItem;
    ti.font = fontPS || "MicrosoftYaHei-Bold";
    ti.size = new UnitValue(sizePt, "pt");
    ti.color = makeRGB(rgb[0], rgb[1], rgb[2]);
    ti.justification = align || Justification.CENTER;
    ti.contents = content;
    ti.position = [x, y];
    return lyr;
}

function buildOneCard(cfg) {
    var pal = PALETTES[cfg.rarity] || PALETTES.white;
    var srcDoc = app.open(new File(RAW_DIR + cfg.file));
    if (srcDoc.mode != DocumentMode.RGB) { srcDoc.changeMode(ChangeMode.RGB); }
    srcDoc.flatten();
    srcDoc.activeLayer.isBackgroundLayer = false;

    var doc = app.documents.add(W, H, 72, "card_" + cfg.id, NewDocumentMode.RGB, DocumentFill.TRANSPARENT);
    fillRect(doc, 0, 0, W, H, pal.bg, 100, "BG_Base");
    addSoftGlow(doc, W * 0.5, H * 0.38, 225, pal.aura, 56, "BG_Aura");
    addSoftGlow(doc, W * 0.5, H * 0.26, 130, pal.core, 30, "BG_Core");

    if (cfg.mode == "hero_cutout" || cfg.mode == "hero_cutout_left3rd") {
        app.activeDocument = srcDoc;
        if (cfg.mode == "hero_cutout_left3rd") {
            srcDoc.crop([0, 0, Math.round(srcDoc.width.as("px") * 0.345), srcDoc.height.as("px")]);
        }
        var sw = srcDoc.width.as("px"), sh = srcDoc.height.as("px");
        magicWandAt(2, 2, 18, false);
        magicWandAt(sw - 3, 2, 18, true);
        magicWandAt(2, sh - 3, 18, true);
        magicWandAt(sw - 3, sh - 3, 18, true);
        magicWandAt(2, sh * 0.5, 18, true);
        magicWandAt(sw - 3, sh * 0.5, 18, true);
        try {
            srcDoc.selection.expand(1);
            srcDoc.selection.feather(0.6);
            srcDoc.selection.clear();
            srcDoc.selection.deselect();
        } catch (e) {}
        try { srcDoc.trim(TrimType.TRANSPARENT, true, true, true, true); } catch (e) {}
        var tw = srcDoc.width.as("px"), th = srcDoc.height.as("px");
        var targetH = Math.max(760, Math.round((500 / tw) * th));
        if (targetH > 960) targetH = 960;
        var targetW = Math.round((targetH / th) * tw);
        srcDoc.resizeImage(UnitValue(targetW, "px"), UnitValue(targetH, "px"), 72, ResampleMethod.BICUBICSHARPER);

        var copied = srcDoc.activeLayer.duplicate(doc, ElementPlacement.PLACEATBEGINNING);
        srcDoc.close(SaveOptions.DONOTSAVECHANGES);

        app.activeDocument = doc;
        copied.name = "HeroArt";
        var b = copied.bounds;
        copied.translate((W * 0.5) - (b[0].as("px") + b[2].as("px")) * 0.5, 30 - b[1].as("px"));

    } else if (cfg.mode == "event_cinema") {
        app.activeDocument = srcDoc;
        var sw = srcDoc.width.as("px"), sh = srcDoc.height.as("px");
        var bgDoc = srcDoc.duplicate("tmp_bg");
        var bgScale = Math.max(W / sw, H / sh);
        bgDoc.resizeImage(UnitValue(Math.round(sw * bgScale), "px"), UnitValue(Math.round(sh * bgScale), "px"), 72, ResampleMethod.BICUBIC);
        var bgLayer = bgDoc.activeLayer.duplicate(doc, ElementPlacement.PLACEATBEGINNING);
        bgDoc.close(SaveOptions.DONOTSAVECHANGES);
        app.activeDocument = doc;
        bgLayer.name = "CinemaBG";
        var bb = bgLayer.bounds;
        bgLayer.translate((W * 0.5) - (bb[0].as("px") + bb[2].as("px")) * 0.5, (H * 0.45) - (bb[1].as("px") + bb[3].as("px")) * 0.5);
        bgLayer.applyGaussianBlur(14);
        bgLayer.opacity = 42;

        app.activeDocument = srcDoc;
        var fgW = 472, fgH = Math.round((fgW / sw) * sh);
        if (fgH > 430) { fgH = 430; fgW = Math.round((fgH / sh) * sw); }
        srcDoc.resizeImage(UnitValue(fgW, "px"), UnitValue(fgH, "px"), 72, ResampleMethod.BICUBICSHARPER);
        var fgLayer = srcDoc.activeLayer.duplicate(doc, ElementPlacement.PLACEATBEGINNING);
        srcDoc.close(SaveOptions.DONOTSAVECHANGES);

        app.activeDocument = doc;
        fgLayer.name = "CinemaMain";
        var fb = fgLayer.bounds;
        var panelY = 365;
        fgLayer.translate((W * 0.5) - (fb[0].as("px") + fb[2].as("px")) * 0.5, panelY - (fb[1].as("px") + fb[3].as("px")) * 0.5);
        var fTop = Math.round(panelY - fgH * 0.5), fBot = Math.round(panelY + fgH * 0.5);
        var fLeft = Math.round((W - fgW) * 0.5), fRight = Math.round((W + fgW) * 0.5);
        var frameLyr = doc.artLayers.add();
        frameLyr.name = "CinemaFrame";
        doc.selection.select([[fLeft, fTop], [fRight, fTop], [fRight, fBot], [fLeft, fBot]]);
        doc.selection.stroke(makeRGB(pal.accent[0], pal.accent[1], pal.accent[2]), 3, StrokeLocation.OUTSIDE, ColorBlendMode.NORMAL, 90, false);
        doc.selection.deselect();

    } else if (cfg.mode == "event_blueprint") {
        app.activeDocument = srcDoc;
        var sw = srcDoc.width.as("px"), sh = srcDoc.height.as("px");
        var fitScale = Math.min(440 / sw, 515 / sh);
        srcDoc.resizeImage(UnitValue(Math.round(sw * fitScale), "px"), UnitValue(Math.round(sh * fitScale), "px"), 72, ResampleMethod.BICUBICSHARPER);
        srcDoc.activeLayer.invert();
        var bpLayer = srcDoc.activeLayer.duplicate(doc, ElementPlacement.PLACEATBEGINNING);
        srcDoc.close(SaveOptions.DONOTSAVECHANGES);

        app.activeDocument = doc;
        bpLayer.name = "BlueprintDiagram";
        bpLayer.blendMode = BlendMode.SCREEN;
        var bpb = bpLayer.bounds;
        bpLayer.translate((W * 0.5) - (bpb[0].as("px") + bpb[2].as("px")) * 0.5, 348 - (bpb[1].as("px") + bpb[3].as("px")) * 0.5);

    } else {
        app.activeDocument = srcDoc;
        var sw = srcDoc.width.as("px"), sh = srcDoc.height.as("px");
        var coverScale = Math.max(W / sw, (H - 110) / sh);
        srcDoc.resizeImage(UnitValue(Math.round(sw * coverScale), "px"), UnitValue(Math.round(sh * coverScale), "px"), 72, ResampleMethod.BICUBICSHARPER);
        var cLayer = srcDoc.activeLayer.duplicate(doc, ElementPlacement.PLACEATBEGINNING);
        srcDoc.close(SaveOptions.DONOTSAVECHANGES);

        app.activeDocument = doc;
        cLayer.name = "EventCover";
        var cb = cLayer.bounds;
        cLayer.translate((W * 0.5) - (cb[0].as("px") + cb[2].as("px")) * 0.5, Math.min(0, -cb[1].as("px")));
        if (cfg.mode == "event_cover_tint") {
            var tint = fillRect(doc, 0, 0, W, H, pal.aura, 42, "ColorGrade");
            tint.blendMode = BlendMode.COLORBLEND;
        }
    }

    var topFade = fillRect(doc, 0, 0, W, 118, [6, 6, 12], 54, "TopFade");
    doc.activeLayer = topFade; topFade.applyGaussianBlur(24);
    var fade = fillRect(doc, 0, H - 220, W, H, [8, 6, 14], 90, "BottomFade");
    doc.activeLayer = fade; fade.applyGaussianBlur(28);
    fillRect(doc, 0, H - 142, W, H, [10, 8, 18], 88, "NameBar");
    fillRect(doc, 28, H - 142, W - 28, H - 138, pal.accent, 96, "AccentLine");

    var border = doc.artLayers.add(); border.name = "InnerFrame";
    doc.selection.select([[10, 10], [W - 10, 10], [W - 10, H - 10], [10, H - 10]]);
    doc.selection.stroke(makeRGB(pal.accent[0], pal.accent[1], pal.accent[2]), 4, StrokeLocation.INSIDE, ColorBlendMode.NORMAL, 88, false);
    doc.selection.deselect();

    var costBg = doc.artLayers.add(); costBg.name = "CostBadge";
    var descC = new ActionDescriptor();
    var refC = new ActionReference(); refC.putProperty(charIDToTypeID("Chnl"), charIDToTypeID("fsel"));
    descC.putReference(charIDToTypeID("null"), refC);
    var ellC = new ActionDescriptor();
    ellC.putUnitDouble(charIDToTypeID("Top "), charIDToTypeID("#Pxl"), 22);
    ellC.putUnitDouble(charIDToTypeID("Left"), charIDToTypeID("#Pxl"), 22);
    ellC.putUnitDouble(charIDToTypeID("Btom"), charIDToTypeID("#Pxl"), 102);
    ellC.putUnitDouble(charIDToTypeID("Rght"), charIDToTypeID("#Pxl"), 102);
    descC.putObject(charIDToTypeID("T   "), charIDToTypeID("Elps"), ellC);
    descC.putBoolean(charIDToTypeID("AntA"), true);
    executeAction(charIDToTypeID("setd"), descC, DialogModes.NO);
    doc.selection.fill(makeRGB(14, 24, 46));
    doc.selection.stroke(makeRGB(90, 215, 255), 5, StrokeLocation.INSIDE, ColorBlendMode.NORMAL, 100, false);
    doc.selection.deselect();
    addText(doc, cfg.cost, 62, 79, 44, [150, 240, 255], "MicrosoftYaHei-Bold", Justification.CENTER, "CostText");

    fillRect(doc, W - 134, 26, W - 22, 78, pal.badgeBg, 90, "RightBadgeBg");
    doc.selection.select([[W - 134, 26], [W - 22, 26], [W - 22, 78], [W - 134, 78]]);
    doc.selection.stroke(makeRGB(pal.accent[0], pal.accent[1], pal.accent[2]), 3, StrokeLocation.INSIDE, ColorBlendMode.NORMAL, 95, false);
    doc.selection.deselect();
    addText(doc, cfg.badge, W - 78, 63, 24, [255, 240, 232], "MicrosoftYaHei-Bold", Justification.CENTER, "RightBadgeText");

    var titleSize = cfg.title.length >= 11 ? 36 : (cfg.title.length >= 8 ? 42 : 48);
    addText(doc, cfg.title, W * 0.5, H - 72, titleSize, [255, 252, 248], "MicrosoftYaHei-Bold", Justification.CENTER, "CardTitle");
    addText(doc, cfg.sub, W * 0.5, H - 28, 18, pal.sub, "MicrosoftYaHeiUI-Bold", Justification.CENTER, "CardSub");

    var outFolder = new Folder(OUT_DIR);
    if (!outFolder.exists) outFolder.create();
    var outFile = new File(OUT_DIR + cfg.id + ".png");
    var opts = new ExportOptionsSaveForWeb();
    opts.format = SaveDocumentType.PNG; opts.PNG8 = false; opts.transparency = false; opts.interlaced = false;
    doc.exportDocument(outFile, ExportType.SAVEFORWEB, opts);
    doc.close(SaveOptions.DONOTSAVECHANGES);
}
