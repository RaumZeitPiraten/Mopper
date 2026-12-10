#pragma once
#include "pm_executable_path.h"
// MAPPER UI-Schrift: kantengeglaettete TrueType-Schrift fuer Werkzeugfenster,
// Pie-Menue und Panels. Rein lokal: stb_truetype.h (Public Domain) liegt im
// Quellordner, die Schriftdatei unter fonts/. Keine neue Systembibliothek.
//
// Sicherheitsnetz: Laesst sich keine Schrift laden (Datei fehlt, GL-Textur
// schlaegt fehl) oder ist MAPPER_UI_FONT=legacy gesetzt, meldet available()
// false und der Aufrufer zeichnet wie bisher mit der Vektor-Strichschrift.
//
// Koordinaten wie bei draw_pie_font(): x = linker Rand, y = Oberkante der
// Grossbuchstaben, size = bisheriger Massstab (1.0 entspricht ca. 10 px Hoehe).
#include <SDL2/SDL.h>
#include <SDL2/SDL_opengl.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <map>
#include <string>
#include <vector>

#define STBTT_STATIC
#define STB_TRUETYPE_IMPLEMENTATION
#include "stb_truetype.h"

#ifndef GL_UNPACK_ROW_LENGTH
#define GL_UNPACK_ROW_LENGTH 0x0CF2
#endif

namespace pm_ui_font {

// em-Groesse in Pixeln pro size-Einheit. 13.8 ergibt bei size 1.0 eine
// Versalhoehe von knapp 10 px, also die Groesse der bisherigen Strichschrift.
constexpr float EM_PER_SIZE = 13.8f;
constexpr int ATLAS_W = 1024, ATLAS_H = 1024;
constexpr int FIRST_ASCII = 32, COUNT_ASCII = 95;      // 32..126
constexpr int FIRST_LATIN = 160, COUNT_LATIN = 96;     // 160..255 (Umlaute, Grad, Mal)
static const int EXTRA_CODEPOINTS[] = {0x2013, 0x2014, 0x2022, 0x2026,
                                       0x2190, 0x2191, 0x2192, 0x2193, 0x2212};
constexpr int COUNT_EXTRA = int(sizeof(EXTRA_CODEPOINTS) / sizeof(EXTRA_CODEPOINTS[0]));

struct SizeEntry {
    std::vector<stbtt_packedchar> ascii, latin, extra;
    float capPx = 0.f;
};
struct ContextTexture { GLuint id = 0; unsigned generation = 0; };
struct State {
    bool tried = false, ok = false;
    std::vector<unsigned char> ttf;
    stbtt_fontinfo info{};
    float capUnits = 700.f;
    stbtt_pack_context pack{};
    bool packOpen = false;
    std::vector<unsigned char> atlas;
    unsigned generation = 1;
    std::map<int, SizeEntry> sizes;
    std::map<void*, ContextTexture> textures; // je GL-Kontext eine Kopie
    std::string path;
};
inline State& state() { static State s; return s; }

// Zusaetzlicher Zeichenabstand in size-Einheiten (fuer gesperrte Versalien).
inline float& tracking() { static float t = 0.f; return t; }

inline bool read_file(const std::filesystem::path& p, std::vector<unsigned char>& out) {
    std::ifstream f(p, std::ios::binary);
    if (!f) return false;
    out.assign(std::istreambuf_iterator<char>(f), std::istreambuf_iterator<char>());
    return out.size() > 1024;
}
inline void open_pack(State& s) {
    if (s.packOpen) stbtt_PackEnd(&s.pack);
    s.atlas.assign(size_t(ATLAS_W) * ATLAS_H, 0);
    s.packOpen = stbtt_PackBegin(&s.pack, s.atlas.data(), ATLAS_W, ATLAS_H, 0, 1, nullptr) != 0;
    if (s.packOpen) stbtt_PackSetSkipMissingCodepoints(&s.pack, 1);
    s.sizes.clear();
    ++s.generation;
}
inline void init() {
    State& s = state();
    if (s.tried) return;
    s.tried = true;
    const char* wish = std::getenv("MAPPER_UI_FONT");
    if (wish && (!std::strcmp(wish, "legacy") || !std::strcmp(wish, "vector"))) {
        std::fprintf(stderr, "[UI] MAPPER_UI_FONT=%s: klassische Strichschrift aktiv.\n", wish);
        return;
    }
    std::vector<std::filesystem::path> candidates;
    if (wish && *wish) candidates.emplace_back(wish);
    std::error_code ec;
    const auto exe = pm_executable_path(ec);
    if (!ec) candidates.push_back(exe.parent_path() / "fonts" / "IBMPlexSansCondensed-Medium.ttf");
    candidates.emplace_back("fonts/IBMPlexSansCondensed-Medium.ttf");
    // Systemschriften nur als Rueckfall, falls der fonts/-Ordner fehlt.
    for (const char* p : {"/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf",
                          "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                          "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
                          "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                          "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
                          "/usr/share/fonts/truetype/piboto/Piboto-Regular.ttf",
                          "/usr/share/fonts/TTF/DejaVuSans.ttf"})
        candidates.emplace_back(p);
    for (const auto& c : candidates) {
        if (!read_file(c, s.ttf)) continue;
        const int offset = stbtt_GetFontOffsetForIndex(s.ttf.data(), 0);
        if (offset < 0 || !stbtt_InitFont(&s.info, s.ttf.data(), offset)) continue;
        int x0 = 0, y0 = 0, x1 = 0, y1 = 0;
        if (stbtt_GetCodepointBox(&s.info, 'H', &x0, &y0, &x1, &y1) && y1 > 0)
            s.capUnits = float(y1);
        open_pack(s);
        if (!s.packOpen) continue;
        s.ok = true; s.path = c.string();
        std::fprintf(stderr, "[UI] Schrift: %s\n", s.path.c_str());
        return;
    }
    std::fprintf(stderr, "[UI] Keine UI-Schrift gefunden; klassische Strichschrift aktiv.\n");
}
inline bool available() { init(); return state().ok; }

inline int pixel_size(float size) {
    return std::clamp(int(std::lround(EM_PER_SIZE * size)), 7, 72);
}
inline SizeEntry* bake(State& s, int px) {
    SizeEntry e;
    e.ascii.resize(COUNT_ASCII); e.latin.resize(COUNT_LATIN); e.extra.resize(COUNT_EXTRA);
    stbtt_pack_range ranges[3] = {};
    ranges[0].font_size = STBTT_POINT_SIZE(float(px));
    ranges[0].first_unicode_codepoint_in_range = FIRST_ASCII;
    ranges[0].num_chars = COUNT_ASCII; ranges[0].chardata_for_range = e.ascii.data();
    ranges[1] = ranges[0];
    ranges[1].first_unicode_codepoint_in_range = FIRST_LATIN;
    ranges[1].num_chars = COUNT_LATIN; ranges[1].chardata_for_range = e.latin.data();
    ranges[2] = ranges[0];
    ranges[2].first_unicode_codepoint_in_range = 0;
    ranges[2].array_of_unicode_codepoints = const_cast<int*>(EXTRA_CODEPOINTS);
    ranges[2].num_chars = COUNT_EXTRA; ranges[2].chardata_for_range = e.extra.data();
    // Kleine Schrift horizontal doppelt abtasten: ruhigeres Schriftbild ohne Hinting.
    stbtt_PackSetOversampling(&s.pack, px <= 20 ? 2 : 1, 1);
    if (!stbtt_PackFontRanges(&s.pack, s.ttf.data(), 0, ranges, 3)) return nullptr;
    e.capPx = s.capUnits * stbtt_ScaleForMappingEmToPixels(&s.info, float(px));
    ++s.generation;
    return &(s.sizes[px] = std::move(e));
}
inline SizeEntry* entry_for(int px) {
    State& s = state();
    auto it = s.sizes.find(px);
    if (it != s.sizes.end()) return &it->second;
    if (SizeEntry* e = bake(s, px)) return e;
    // Atlas voll: verwerfen und nur die aktuell verlangte Groesse neu aufbauen.
    open_pack(s);
    if (!s.packOpen) { s.ok = false; return nullptr; }
    SizeEntry* e = bake(s, px);
    if (!e) s.ok = false;
    return e;
}
// UTF-8 dekodieren; ungueltige Folgen werden als '?' gezeigt.
inline int next_codepoint(const unsigned char*& p) {
    const unsigned c = *p++;
    if (c < 0x80) return int(c);
    if ((c & 0xE0) == 0xC0 && (p[0] & 0xC0) == 0x80) { const int v = int(((c & 0x1F) << 6) | (p[0] & 0x3F)); p += 1; return v; }
    if ((c & 0xF0) == 0xE0 && (p[0] & 0xC0) == 0x80 && (p[1] & 0xC0) == 0x80) {
        const int v = int(((c & 0x0F) << 12) | ((p[0] & 0x3F) << 6) | (p[1] & 0x3F)); p += 2; return v; }
    if ((c & 0xF8) == 0xF0) { for (int i = 0; i < 3 && (*p & 0xC0) == 0x80; ++i) ++p; return '?'; }
    return '?';
}
inline const stbtt_packedchar* glyph(const SizeEntry& e, int cp) {
    const stbtt_packedchar* g = nullptr;
    if (cp >= FIRST_ASCII && cp < FIRST_ASCII + COUNT_ASCII) g = &e.ascii[cp - FIRST_ASCII];
    else if (cp >= FIRST_LATIN && cp < FIRST_LATIN + COUNT_LATIN) g = &e.latin[cp - FIRST_LATIN];
    else for (int i = 0; i < COUNT_EXTRA; ++i) if (EXTRA_CODEPOINTS[i] == cp) { g = &e.extra[i]; break; }
    if (!g || (g->xadvance <= 0.f && g->x1 == g->x0)) g = &e.ascii['?' - FIRST_ASCII];
    return g;
}
inline float width(float size, const char* text) {
    if (!text || !*text || !available()) return 0.f;
    const SizeEntry* e = entry_for(pixel_size(size));
    if (!e) return 0.f;
    const float extra = tracking() * size;
    float w = 0.f; int n = 0;
    for (const unsigned char* p = reinterpret_cast<const unsigned char*>(text); *p; ++n)
        w += glyph(*e, next_codepoint(p))->xadvance + extra;
    return n ? w - extra : 0.f;
}
inline GLuint texture_for_current_context() {
    State& s = state();
    void* ctx = SDL_GL_GetCurrentContext();
    if (!ctx) return 0;
    ContextTexture& t = s.textures[ctx];
    if (t.id && t.generation == s.generation) return t.id;
    GLint oldAlign = 4, oldRow = 0;
    glGetIntegerv(GL_UNPACK_ALIGNMENT, &oldAlign);
    glGetIntegerv(GL_UNPACK_ROW_LENGTH, &oldRow);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glPixelStorei(GL_UNPACK_ROW_LENGTH, 0);
    if (!t.id) {
        glGenTextures(1, &t.id);
        if (!t.id) { glPixelStorei(GL_UNPACK_ALIGNMENT, oldAlign); glPixelStorei(GL_UNPACK_ROW_LENGTH, oldRow); return 0; }
        glBindTexture(GL_TEXTURE_2D, t.id);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP);
    } else glBindTexture(GL_TEXTURE_2D, t.id);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_ALPHA, ATLAS_W, ATLAS_H, 0, GL_ALPHA, GL_UNSIGNED_BYTE, s.atlas.data());
    glPixelStorei(GL_UNPACK_ALIGNMENT, oldAlign);
    glPixelStorei(GL_UNPACK_ROW_LENGTH, oldRow);
    t.generation = s.generation;
    return t.id;
}
// Vor SDL_GL_DeleteContext aufrufen, damit keine veraltete Textur-ID bleibt.
inline void release_context(void* ctx) {
    State& s = state();
    auto it = s.textures.find(ctx);
    if (it == s.textures.end()) return;
    if (it->second.id && SDL_GL_GetCurrentContext() == ctx) glDeleteTextures(1, &it->second.id);
    s.textures.erase(it);
}
// Zeichnet mit der aktuellen glColor. Rueckgabe false => Aufrufer nutzt die Strichschrift.
inline bool draw(float x, float y, float size, const char* text) {
    if (!text || !*text) return true;
    if (!available()) return false;
    const int px = pixel_size(size);
    const SizeEntry* e = entry_for(px);
    if (!e) return false;
    // Zustand sichern: Aufrufer zeichnen danach wieder untexturierte Flaechen.
    glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_TEXTURE_BIT);
    const GLuint tex = texture_for_current_context();
    if (!tex) { glPopAttrib(); return false; }
    glEnable(GL_TEXTURE_2D);
    glBindTexture(GL_TEXTURE_2D, tex);
    glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    // Versalien vertikal dort zentrieren, wo die Strichschrift optisch sass.
    float penX = std::round(x);
    float penY = std::round(y + 4.7f * size + e->capPx * .5f);
    const float extra = tracking() * size;
    glBegin(GL_QUADS);
    for (const unsigned char* p = reinterpret_cast<const unsigned char*>(text); *p;) {
        const int cp = next_codepoint(p);
        const stbtt_packedchar* g = glyph(*e, cp);
        const float gx0 = penX + g->xoff, gy0 = penY + g->yoff;
        const float gx1 = penX + g->xoff2, gy1 = penY + g->yoff2;
        const float u0 = g->x0 / float(ATLAS_W), v0 = g->y0 / float(ATLAS_H);
        const float u1 = g->x1 / float(ATLAS_W), v1 = g->y1 / float(ATLAS_H);
        glTexCoord2f(u0, v0); glVertex2f(gx0, gy0);
        glTexCoord2f(u1, v0); glVertex2f(gx1, gy0);
        glTexCoord2f(u1, v1); glVertex2f(gx1, gy1);
        glTexCoord2f(u0, v1); glVertex2f(gx0, gy1);
        penX += g->xadvance + extra;
    }
    glEnd();
    glPopAttrib();
    return true;
}
// Rueckfall-Hilfe: UTF-8-Umlaute fuer die reine ASCII-Strichschrift umschreiben.
inline std::string ascii_fallback(const char* text) {
    std::string out;
    for (const unsigned char* p = reinterpret_cast<const unsigned char*>(text); *p;) {
        const int cp = next_codepoint(p);
        switch (cp) {
        case 0xC4: case 0xE4: out += "AE"; break;
        case 0xD6: case 0xF6: out += "OE"; break;
        case 0xDC: case 0xFC: out += "UE"; break;
        case 0xDF: out += "SS"; break;
        case 0xB7: case 0x2022: out += "-"; break;
        case 0x2013: case 0x2014: case 0x2212: out += "-"; break;
        case 0x2026: out += "..."; break;
        default: out += (cp < 0x80) ? char(cp) : '?';
        }
    }
    return out;
}
} // namespace pm_ui_font
