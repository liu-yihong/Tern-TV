-- SPDX-License-Identifier: GPL-3.0-or-later
-- app/data.lua — text sanitising + M3U/TXT parsing + channel finalise + parse-cache I/O (M1 extraction)
-- State/constants are injected by main.lua; behaviour and log strings unchanged from v2.8.
local M = {}

-- F13: only streaming schemes in playlists are opened (mpv runs as root, so a
-- third-party playlist must not be able to name file://, av://, edl://, ...).
-- Keys are lower-case scheme names; matching in isAllowedURL is case-insensitive.
local ALLOWED_URL_SCHEMES = {
    http = true, https = true,
    rtmp = true, rtmps = true, rtmpt = true, rtmpe = true,
    rtsp = true, rtsps = true,
    rtp = true, udp = true, srt = true,
    mms = true, mmsh = true, mmst = true,
}

local function isAllowedURL(url)
    if type(url) ~= "string" then return false end
    local scheme = url:match("^(%a[%w+.-]*)://%S+$")
    if not scheme then return false end
    return ALLOWED_URL_SCHEMES[scheme:lower()] == true
end

-- Also expose the pure allowlist helpers on the module itself (the per-instance
-- table returns them too). Tests and tooling can use either form.
M.URL_SCHEMES = ALLOWED_URL_SCHEMES
M.isAllowedURL = isAllowedURL

-- F10: write via a temp file in the same directory and rename over the target,
-- so a power loss can never leave a half-written state/cache file. On Windows
-- os.rename cannot replace an existing file, hence the remove+rename fallback.
-- N7: flush the temp file to the card before the rename (exfat has no journal).
-- LuaJIT FFI; silently a no-op when ffi/fsync is unavailable (e.g. Windows).
local function fsyncFile(path)
    local ok, ffi = pcall(require, "ffi")
    if not ok or not ffi then return false end
    pcall(ffi.cdef, "int open(const char *pathname, int flags, ...); int fsync(int fd); int close(int fd);")
    local okAll, synced = pcall(function()
        local fd = ffi.C.open(path, 0) -- O_RDONLY
        if fd == nil or fd < 0 then return false end
        local okSync = pcall(function() return ffi.C.fsync(fd) end)
        pcall(function() return ffi.C.close(fd) end)
        return okSync
    end)
    return okAll and synced == true
end
local function writeFileAtomic(path, writeBody)
    local tmp = path .. ".tmp"
    local f = io.open(tmp, "w")
    if not f then return false end
    local ok = pcall(writeBody, f)
    local closed = f:close()
    if not ok or closed == nil then os.remove(tmp); return false end
    fsyncFile(tmp) -- N7: data must reach the card before the rename
    if os.rename(tmp, path) then return true end
    if package.config:sub(1, 1) == "\\" then
        os.remove(path)
        if os.rename(tmp, path) then return true end
    end
    os.remove(tmp)
    return false
end

function M.new(ctx)
    local log, getCwd = ctx.log, ctx.getCwd
    local CACHE_VERSION, SKIP_GROUP_MARK = ctx.CACHE_VERSION, ctx.SKIP_GROUP_MARK

    -- 单行化（mpvurl/retry/resume 的字段不能含换行/制表符）
    local function sanitizeLine(s)
        return (tostring(s or ""):gsub("[\r\n\t]", " "))
    end

    -- HTTP 头值（UA/REF）清洗：去控制字符，限制长度
    local function sanitizeHeaderValue(s)
        if not s then return "" end
        s = tostring(s):gsub("[\r\n\t]", " ")
        s = s:match("^%s*(.-)%s*$") or ""
        if #s > 400 then s = s:sub(1, 400) end
        return s
    end

    -- 清理字符串中的 BOM、零宽字符、控制字符、字体不支持的装饰符号（解决乱码/豆腐块）
    -- 注意：LuaJIT(Lua 5.1) 不支持 \xNN 转义，必须用 string.char()。
    -- 字体为 LiberationSans + DroidSansFallback：emoji(4字节) 与 U+2300-2BFF 装饰符号不保证有字形，统一过滤。
    local function cleanText(s)
        if not s then return "" end
        if s:sub(1, 3) == string.char(239, 187, 191) then
            s = s:sub(4)
        end
        local result = {}
        local i = 1
        while i <= #s do
            local b = s:byte(i)
            local len = 1
            if b >= 240 then len = 4      -- 4字节: emoji/生僻字，字体不支持，过滤
            elseif b >= 224 then len = 3  -- 3字节: 中文等
            elseif b >= 192 then len = 2  -- 2字节: 拉丁扩展等
            end
            local char = s:sub(i, i + len - 1)
            if len == 4 then
                -- 跳过 emoji 等 4 字节字符
            elseif len == 3 and b == 226 then
                -- F3: a lone/truncated UTF-8 sequence must never throw (nil to number compare)
                local b2 = s:byte(i + 1) or 0
                local b3 = s:byte(i + 2) or 0
                -- 过滤零宽字符 (E2 80 8B-8F, E2 80 AA-AE)、键帽 (E2 83 90-BF)、
                -- 装饰/emoji 符号 U+2300-23FF / U+2600-27BF / U+2B00-2BFF
                if (b2 == 128 and (b3 >= 139 and b3 <= 143 or b3 >= 170 and b3 <= 174))
                   or (b2 == 131 and b3 >= 144 and b3 <= 191)
                   or (b2 >= 140 and b2 <= 143)
                   or (b2 >= 152 and b2 <= 158)
                   or (b2 >= 172 and b2 <= 175) then
                    -- 跳过
                else
                    result[#result + 1] = char
                end
            elseif len == 3 and b == 239 then
                local b2 = s:byte(i + 1) or 0
                local b3 = s:byte(i + 2) or 0
                -- 变体选择符 (U+FE00-FE0F: EF B8 80-8F) 与 BOM/零宽不换行空格 (EF BB BF)
                if (b2 == 184 and b3 >= 128 and b3 <= 143) or (b2 == 187 and b3 == 191) then
                    -- 跳过
                else
                    result[#result + 1] = char
                end
            elseif len == 2 and b == 194 and s:byte(i + 1) == 173 then
                -- 软连字符 (C2 AD) 跳过
            elseif b < 32 and b ~= 9 then
                -- ASCII 控制字符跳过
            elseif b == 127 then
                -- DEL 跳过
            else
                result[#result + 1] = char
            end
            i = i + len
        end
        s = table.concat(result)
        s = s:match("^%s*(.-)%s*$") or s
        return s
    end

    -- ============ 解析（D2/D3/D4/D5/D8） ============
    -- 去重、跳过更新时间分组、按分组键计算 lineNo/lineTotal
    local function finalizeChannels(raw)
        local out = {}
        local seen = {}
        for _, c in ipairs(raw) do
            local group = c.group or "未分组"
            if not group:find(SKIP_GROUP_MARK, 1, true) then
                local key = c.key or c.name or ""
                key = sanitizeLine(key)
                local url = sanitizeLine(c.url)
                local dedupeKey = key .. "\0" .. url
                if not seen[dedupeKey] then
                    seen[dedupeKey] = true
                    out[#out + 1] = {
                        name = sanitizeLine(c.name),
                        url = url,
                        group = sanitizeLine(group),
                        key = key,
                        ua = c.ua or "",
                        ref = c.ref or "",
                        lineNo = 1,
                        lineTotal = 1,
                    }
                end
            end
        end
        local counts = {}
        for _, c in ipairs(out) do
            counts[c.key] = (counts[c.key] or 0) + 1
        end
        local seenNo = {}
        for _, c in ipairs(out) do
            seenNo[c.key] = (seenNo[c.key] or 0) + 1
            c.lineNo = seenNo[c.key]
            c.lineTotal = counts[c.key]
        end
        return out
    end

    -- M3U 解析（D2 显示名优先、D4 每条重置、D5 任意协议 + UA/REF）
    local function parseM3U(content)
        local raw = {}
        local curName, curKey, curGroup = nil, nil, "未分组"
        local curUA, curRef = "", ""
        local curId = ""
        for line in content:gmatch("[^\r\n]+") do
            local trimmed = line:match("^%s*(.-)%s*$") or line
            if trimmed:sub(1, 1) == "#" then
                if trimmed:sub(1, 7) == "#EXTINF" then
                    -- D4: 每条 #EXTINF 重置上一轨道信息，避免串组/串 UA
                    curGroup = "未分组"
                    curId = ""
                    curUA = ""
                    curRef = ""
                    curKey = nil
                    local g = trimmed:match('group%-title%s*=%s*"([^"]*)"')
                    if g then curGroup = cleanText(g) end
                    local tn = trimmed:match('tvg%-name%s*=%s*"([^"]*)"')
                    local ti = trimmed:match('tvg%-id%s*=%s*"([^"]*)"')
                    if ti then curId = cleanText(ti) end
                    -- D2: 显示名 = 最后一个逗号后的文本；为空才回退 tvg-name
                    local display = trimmed:match(",([^,]*)$")
                    display = display and cleanText(display) or ""
                    local tvgName = tn and cleanText(tn) or ""
                    curName = display
                    if curName == "" then curName = tvgName end
                    if curName == "" then curName = nil end
                    -- D2: 分组键 = tvg-name > tvg-id > 显示名
                    local keySrc = tvgName
                    if keySrc == "" then keySrc = curId end
                    if keySrc == "" then keySrc = curName or "" end
                    curKey = keySrc
                else
                    -- D5: #EXTVLCOPT / #EXTHTTP 携带 UA / Referrer
                    local ua = trimmed:match("^#EXTVLCOPT:%s*http%-user%-agent=(.*)$")
                    if ua then curUA = sanitizeHeaderValue(ua) end
                    local ref = trimmed:match("^#EXTVLCOPT:%s*http%-referr?er=(.*)$")
                    if ref then curRef = sanitizeHeaderValue(ref) end
                    if trimmed:sub(1, 8) == "#EXTHTTP" then
                        local body = trimmed:match("^#EXTHTTP:%s*(.*)$") or trimmed
                        local hua = body:match('"User%-Agent"%s*:%s*"([^"]*)"') or body:match('"user%-agent"%s*:%s*"([^"]*)"')
                        if hua then curUA = sanitizeHeaderValue(hua) end
                        local href = body:match('"Referer"%s*:%s*"([^"]*)"') or body:match('"referer"%s*:%s*"([^"]*)"')
                            or body:match('"Referrer"%s*:%s*"([^"]*)"') or body:match('"referrer"%s*:%s*"([^"]*)"')
                        if href then curRef = sanitizeHeaderValue(href) end
                    end
                end
            else
                -- D5/F13: only allowlisted streaming schemes (http/https/rtmp/rtsp/rtp/udp/...)
                -- are accepted; file/av/edl and other local/mpv-internal schemes are dropped.
                local url = isAllowedURL(trimmed) and trimmed or nil
                if url and curName then
                    raw[#raw + 1] = {
                        name = curName, url = url, group = curGroup,
                        key = curKey or curName, ua = curUA, ref = curRef,
                    }
                    curName = nil
                end
            end
        end
        return finalizeChannels(raw)
    end

    -- TXT 解析（D3）: 分组,#genre# / 名称,URL / 名称,URL1#URL2
    local function parseTXT(content)
        local raw = {}
        local group = "未分组"
        for line in content:gmatch("[^\r\n]+") do
            local a, b = line:match("^%s*(.-)%s*,%s*(.-)%s*$")
            if a and b and a ~= "" then
                if b == "#genre#" then
                    group = cleanText(a)
                    if group == "" then group = "未分组" end
                else
                    local name = cleanText(a)
                    if name ~= "" then
                        for url in b:gmatch("[^#]+") do
                            url = url:match("^%s*(.-)%s*$") or url
                            -- N3: 去掉 TXT 常见 "$备注" 后缀（如 http://a/b.m3u8$线路1 → http://a/b.m3u8）
                            url = url:gsub("%$.*$", "")
                            url = url:match("^%s*(.-)%s*$") or url
                            if isAllowedURL(url) then
                                raw[#raw + 1] = {
                                    name = name, url = url, group = group,
                                    key = name, ua = "", ref = "",
                                }
                            end
                        end
                    end
                end
            end
        end
        return finalizeChannels(raw)
    end

    -- D3: 按内容选择解析器（含 #EXTINF/#EXTM3U → M3U，否则 TXT），不依赖扩展名
    local function parsePlaylist(content)
        if not content or content == "" then return {} end
        if content:find("#EXTINF", 1, true) or content:find("#EXTM3U", 1, true) then
            return parseM3U(content)
        end
        return parseTXT(content)
    end

    -- ============ 缓存（D1） ============
    local function djb2(s)
        local h = 5381
        s = tostring(s or "")
        for i = 1, #s do
            h = (h * 33 + s:byte(i)) % 4294967296
        end
        return string.format("%08x", h)
    end

    local function cachePath(sf)
        return getCwd() .. "/.cache_" .. djb2(sf.real or sf.file) .. ".dat"
    end

    local function saveCache(sf, channels)
        local ok = writeFileAtomic(cachePath(sf), function(f)
            f:write(tostring(CACHE_VERSION) .. "\n")
            f:write(sanitizeLine(sf.file) .. "\n")
            f:write(tostring(sf.mtime or 0) .. "\n")
            f:write(tostring(sf.size or 0) .. "\n")
            f:write(tostring(#channels) .. "\n")
            for _, c in ipairs(channels) do
                f:write(sanitizeLine(c.name) .. "\t" .. sanitizeLine(c.url) .. "\t" .. sanitizeLine(c.group) .. "\t"
                    .. tostring(c.lineNo or 1) .. "\t" .. tostring(c.lineTotal or 1) .. "\t"
                    .. sanitizeLine(c.key or c.name) .. "\t" .. sanitizeLine(c.ua) .. "\t" .. sanitizeLine(c.ref) .. "\n")
            end
        end)
        if not ok then
            log("缓存保存失败: " .. sf.name)
            return false
        end
        log("缓存已保存: " .. sf.name .. " (" .. #channels .. " 频道)")
        return true
    end

    -- 读取缓存并校验 版本/源路径/mtime/大小/条目数（任一不符即拒绝）
    local function loadCache(sf)
        local f = io.open(cachePath(sf), "r")
        if not f then return nil end
        local ver = tonumber(f:read("*l"))
        local cachedPath = f:read("*l")
        local cachedMtime = tonumber(f:read("*l"))
        local cachedSize = tonumber(f:read("*l"))
        local count = tonumber(f:read("*l"))
        local function reject(reason)
            f:close()
            log("缓存失效(" .. reason .. "): " .. sf.name)
            return nil
        end
        if ver ~= CACHE_VERSION then return reject("版本不符") end
        if cachedPath ~= sanitizeLine(sf.file) then return reject("源路径不符") end
        if cachedMtime ~= (sf.mtime or 0) then return reject("源文件已修改") end
        if cachedSize ~= (sf.size or 0) then return reject("源文件大小变化") end
        if not count or count < 0 then return reject("文件损坏") end
        local channels = {}
        for _ = 1, count do
            local line = f:read("*l")
            if not line then break end
            local name, url, group, lineNo, lineTotal, key, ua, ref = line:match(
                "^(.-)\t(.-)\t(.-)\t(%d+)\t(%d+)\t(.-)\t(.-)\t(.-)$")
            if name and url then
                channels[#channels + 1] = {
                    name = name, url = url, group = group,
                    lineNo = tonumber(lineNo) or 1,
                    lineTotal = tonumber(lineTotal) or 1,
                    key = (key ~= "" and key) or name,
                    ua = ua or "", ref = ref or "",
                }
            end
        end
        f:close()
        if #channels ~= count then
            log("缓存失效(条目数不符): " .. sf.name)
            return nil
        end
        log("缓存命中: " .. sf.name .. " (" .. #channels .. " 频道)")
        return channels
    end

    -- N6: fast channel count from an existing cache header (first 5 lines only).
    -- Returns the cached count when the header matches this source (same checks as
    -- loadCache), else nil. Never parses the playlist and never logs, so the source
    -- list can show counts without loading channels on the UI thread.
    local function cacheCount(sf)
        local f = io.open(cachePath(sf), "r")
        if not f then return nil end
        local ver = tonumber(f:read("*l"))
        local cachedPath = f:read("*l")
        local cachedMtime = tonumber(f:read("*l"))
        local cachedSize = tonumber(f:read("*l"))
        local count = tonumber(f:read("*l"))
        f:close()
        if ver ~= CACHE_VERSION then return nil end
        if cachedPath ~= sanitizeLine(sf.file) then return nil end
        if cachedMtime ~= (sf.mtime or 0) then return nil end
        if cachedSize ~= (sf.size or 0) then return nil end
        if not count or count < 0 then return nil end
        return count
    end
    return {
        sanitizeLine = sanitizeLine,
        sanitizeHeaderValue = sanitizeHeaderValue,
        cleanText = cleanText,
        URL_SCHEMES = ALLOWED_URL_SCHEMES,
        isAllowedURL = isAllowedURL,
        finalizeChannels = finalizeChannels,
        parseM3U = parseM3U,
        parseTXT = parseTXT,
        parsePlaylist = parsePlaylist,
        djb2 = djb2,
        cachePath = cachePath,
        saveCache = saveCache,
        loadCache = loadCache,
        cacheCount = cacheCount,
    }
end

return M
