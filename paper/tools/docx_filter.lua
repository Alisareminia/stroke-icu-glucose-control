-- Pandoc filter used by tools/make_docx.py: turns the markers left by the LaTeX pre-pass into Word structure
-- (page breaks, section breaks, centred title lines, unindented paragraphs, table notes, reference entries).
local function marker(txt) return pandoc.Para({pandoc.Str(txt)}) end

local function styled(style, blocks)
  return pandoc.Div(blocks, pandoc.Attr("", {}, {["custom-style"] = style}))
end

local function all_strong(inl)
  local seen = false
  for _, x in ipairs(inl) do
    if x.t == "Strong" then seen = true
    elseif x.t ~= "Space" and x.t ~= "SoftBreak" then return false end
  end
  return seen
end

function Para(p)
  local c = p.content
  if #c > 0 and c[1].t == "Str" and c[1].text == "NOINDENTMARK" then
    c:remove(1)
    while #c > 0 and (c[1].t == "Space" or c[1].t == "SoftBreak") do c:remove(1) end
    return styled("First Paragraph", {pandoc.Para(c)})
  end
end

function Div(d)
  local cls = d.classes[1]
  if cls == "pgbrk" then return marker("@@PAGEBREAK@@") end
  if cls == "medskip" then return marker("@@MEDSKIP@@") end
  if cls == "landscape" then
    local out = {marker("@@SECT_PORTRAIT@@")}
    for _, b in ipairs(d.content) do table.insert(out, b) end
    table.insert(out, marker("@@SECT_LANDSCAPE@@"))
    return out
  end
  if cls == "center" then
    local out = {}
    for _, b in ipairs(d.content) do
      if b.t == "Para" and all_strong(b.content) then table.insert(out, styled("Title Line", {b}))
      elseif b.t == "Para" or b.t == "Plain" then table.insert(out, styled("Centered", {pandoc.Para(b.content)}))
      else table.insert(out, b) end
    end
    return out
  end
  if cls == "tablenote" then
    local out = {}
    for _, b in ipairs(d.content) do
      if b.t == "Para" or b.t == "Plain" then table.insert(out, styled("Table Note", {pandoc.Para(b.content)}))
      else table.insert(out, b) end
    end
    return out
  end
  if cls == "bibentry" then
    -- first token REFIDn<k>n, then the label "[k]"; the label becomes a bookmark that the citations link to
    local p = d.content[1]
    local c = p.content
    local id = c[1].text:match("^REFID(%w+)$")
    c:remove(1)
    while c[1].t == "Space" or c[1].t == "SoftBreak" do c:remove(1) end
    local label = c[1]; c:remove(1)
    while #c > 0 and (c[1].t == "Space" or c[1].t == "SoftBreak") do c:remove(1) end
    local inl = pandoc.List({pandoc.Span({label}, pandoc.Attr(id)), pandoc.RawInline("openxml", "<w:r><w:tab/></w:r>")})
    inl:extend(c)
    return styled("Bibliography", {pandoc.Para(inl)})
  end
end
