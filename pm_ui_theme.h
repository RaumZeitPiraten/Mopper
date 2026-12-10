#pragma once
// MAPPER UI-Thema: EINE Quelle fuer Farben, Masse und geglaettete Grundformen.
// Alle Bedienelemente (Werkzeugfenster, Zeitleiste, Pie-Menue) lesen ihre
// Farben von hier; eine Palettenaenderung ist damit eine Aenderung an einer Stelle.
// Reine Fixed-Function-OpenGL-Geometrie: laeuft unveraendert auf Pi 4/5 und Desktop.
#include <SDL2/SDL_opengl.h>
#include <algorithm>
#include <cmath>

namespace ui {
struct Col { float r, g, b, a; };
constexpr Col with_alpha(Col c, float a) { return {c.r, c.g, c.b, a}; }
inline Col mix(Col a, Col b, float t) {
    return {a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t, a.a + (b.a - a.a) * t};
}

// ---- Palette: Nachtblau-Schwarz, ein Tuerkis als Signal, Bernstein fuer Schwellen
constexpr Col BG          {.024f, .035f, .043f, 1.f}; // Fenstergrund
constexpr Col SURFACE     {.052f, .076f, .091f, 1.f}; // Karten, Zeilen
constexpr Col SURFACE_HI  {.082f, .118f, .138f, 1.f}; // Schalter, Hover auf Karten
constexpr Col SURFACE_TOP {.112f, .160f, .184f, 1.f}; // Hover auf Schaltern
constexpr Col LINE        {.128f, .182f, .206f, 1.f}; // Haarlinien, Spuren
constexpr Col ACCENT      {.250f, .880f, .820f, 1.f}; // Tuerkis (Signal)
constexpr Col ACCENT_MID  {.150f, .560f, .560f, 1.f}; // Raender aktiver Schalter
constexpr Col ACCENT_DEEP {.055f, .215f, .230f, 1.f}; // Flaeche aktiver Schalter
constexpr Col TEXT        {.870f, .940f, .945f, 1.f};
constexpr Col TEXT_DIM    {.560f, .690f, .715f, 1.f};
constexpr Col TEXT_MUTE   {.360f, .470f, .500f, 1.f};
constexpr Col WARN        {.970f, .740f, .330f, 1.f}; // Schwelle, Pause
constexpr Col DANGER      {.940f, .450f, .480f, 1.f}; // Hide, Schliessen, Loeschen
constexpr Col BLUR        {.380f, .760f, 1.00f, 1.f}; // Blur-Griffe der Zeitleiste
constexpr Col WHITE       {.980f, .990f, .990f, 1.f};

// ---- Masse des Werkzeugfensters (Modellzeilen unterhalb der Zeitleiste)
constexpr float ROW_BUTTON = 27.f, STEP_BUTTON = 32.f;
constexpr float ROW_SLIDER = 34.f, STEP_SLIDER = 38.f;
constexpr float ROW_HEADER = 28.f, STEP_HEADER = 33.f;
constexpr float ROW_TEXT   = 20.f, STEP_TEXT   = 23.f;
constexpr float RADIUS = 5.f;

inline void color(Col c) { glColor4f(c.r, c.g, c.b, c.a); }

// Scharfkantiges Rechteck fuer 1-px-Haarlinien (bewusst ohne Glaettung).
inline void rect(float x, float y, float w, float h, Col c) {
    color(c);
    glBegin(GL_QUADS);
    glVertex2f(x, y); glVertex2f(x + w, y); glVertex2f(x + w, y + h); glVertex2f(x, y + h);
    glEnd();
}
// Umriss eines abgerundeten Rechtecks: Punkte + nach aussen zeigende Normalen.
struct Outline { float px[48], py[48], nx[48], ny[48]; int n = 0; };
inline Outline outline_rrect(float x, float y, float w, float h, float radius) {
    Outline o;
    const float rad = std::clamp(radius, 0.f, std::min(w, h) * .5f);
    const int seg = rad < .75f ? 1 : std::clamp(int(rad * .9f) + 2, 3, 10);
    const float cx[4] = {x + w - rad, x + w - rad, x + rad, x + rad};
    const float cy[4] = {y + rad, y + h - rad, y + h - rad, y + rad};
    for (int corner = 0; corner < 4; ++corner)
        for (int j = 0; j <= seg; ++j) {
            const float a = (-90.f + corner * 90.f + 90.f * float(j) / float(seg)) * 3.14159265f / 180.f;
            const float c = std::cos(a), s = std::sin(a);
            o.px[o.n] = cx[corner] + c * rad; o.py[o.n] = cy[corner] + s * rad;
            o.nx[o.n] = c; o.ny[o.n] = s; ++o.n;
        }
    return o;
}
// Band zwischen zwei Abstaenden zur Kontur (positiv = aussen), je mit eigener Deckkraft.
inline void outline_band(const Outline& o, Col c, float off0, float a0, float off1, float a1) {
    glBegin(GL_TRIANGLE_STRIP);
    for (int i = 0; i <= o.n; ++i) {
        const int k = i % o.n;
        glColor4f(c.r, c.g, c.b, c.a * a0);
        glVertex2f(o.px[k] + o.nx[k] * off0, o.py[k] + o.ny[k] * off0);
        glColor4f(c.r, c.g, c.b, c.a * a1);
        glVertex2f(o.px[k] + o.nx[k] * off1, o.py[k] + o.ny[k] * off1);
    }
    glEnd();
}
// Gefuelltes, an den Kanten geglaettetes abgerundetes Rechteck.
inline void rrect(float x, float y, float w, float h, float radius, Col c) {
    if (w <= 0.f || h <= 0.f || c.a <= 0.f) return;
    const Outline o = outline_rrect(x, y, w, h, radius);
    color(c);
    glBegin(GL_TRIANGLE_FAN);
    glVertex2f(x + w * .5f, y + h * .5f);
    for (int i = 0; i <= o.n; ++i) {
        const int k = i % o.n;
        glVertex2f(o.px[k] - o.nx[k] * .5f, o.py[k] - o.ny[k] * .5f);
    }
    glEnd();
    outline_band(o, c, -.5f, 1.f, .5f, 0.f);
}
// Geglaettete Randlinie (innen liegend) eines abgerundeten Rechtecks.
inline void rrect_stroke(float x, float y, float w, float h, float radius, float thickness, Col c) {
    if (w <= 0.f || h <= 0.f || c.a <= 0.f) return;
    const Outline o = outline_rrect(x, y, w, h, radius);
    outline_band(o, c, .5f, 0.f, -.5f, 1.f);
    if (thickness > 1.f) outline_band(o, c, -.5f, 1.f, -thickness + .5f, 1.f);
    outline_band(o, c, -thickness + .5f, 1.f, -thickness - .5f, 0.f);
}
// Weicher Schein/Schatten um ein abgerundetes Rechteck.
inline void rrect_glow(float x, float y, float w, float h, float radius, float spread, Col c) {
    const Outline o = outline_rrect(x, y, w, h, radius);
    outline_band(o, c, 0.f, 1.f, spread, 0.f);
}
inline void circle(float cx, float cy, float r, Col c) {
    if (r <= 0.f || c.a <= 0.f) return;
    const int seg = std::clamp(int(r * 2.2f) + 8, 10, 64);
    color(c);
    glBegin(GL_TRIANGLE_FAN);
    glVertex2f(cx, cy);
    const float inner = std::max(0.f, r - .5f);
    for (int i = 0; i <= seg; ++i) {
        const float a = float(i) * 6.2831853f / float(seg);
        glVertex2f(cx + std::cos(a) * inner, cy + std::sin(a) * inner);
    }
    glEnd();
    glBegin(GL_TRIANGLE_STRIP);
    for (int i = 0; i <= seg; ++i) {
        const float a = float(i) * 6.2831853f / float(seg), ca = std::cos(a), sa = std::sin(a);
        glColor4f(c.r, c.g, c.b, c.a); glVertex2f(cx + ca * inner, cy + sa * inner);
        glColor4f(c.r, c.g, c.b, 0.f); glVertex2f(cx + ca * (r + .5f), cy + sa * (r + .5f));
    }
    glEnd();
}
inline void ring(float cx, float cy, float r, float thickness, Col c) {
    const int seg = std::clamp(int(r * 1.6f) + 12, 16, 96);
    const float h = thickness * .5f;
    const float radii[4] = {r - h - .5f, r - h + .5f, r + h - .5f, r + h + .5f};
    const float alpha[4] = {0.f, 1.f, 1.f, 0.f};
    for (int band = 0; band < 3; ++band) {
        glBegin(GL_TRIANGLE_STRIP);
        for (int i = 0; i <= seg; ++i) {
            const float a = float(i) * 6.2831853f / float(seg), ca = std::cos(a), sa = std::sin(a);
            glColor4f(c.r, c.g, c.b, c.a * alpha[band]);
            glVertex2f(cx + ca * radii[band], cy + sa * radii[band]);
            glColor4f(c.r, c.g, c.b, c.a * alpha[band + 1]);
            glVertex2f(cx + ca * radii[band + 1], cy + sa * radii[band + 1]);
        }
        glEnd();
    }
}
// Geglaettete Linie beliebiger Staerke.
inline void line(float x0, float y0, float x1, float y1, float thickness, Col c) {
    float dx = x1 - x0, dy = y1 - y0;
    const float len = std::sqrt(dx * dx + dy * dy);
    if (len < .001f) return;
    dx /= len; dy /= len;
    const float nx = -dy, ny = dx, h = thickness * .5f;
    const float off[4] = {-h - .5f, -h + .5f, h - .5f, h + .5f};
    const float alpha[4] = {0.f, 1.f, 1.f, 0.f};
    glBegin(GL_TRIANGLE_STRIP);
    for (int i = 0; i < 4; ++i) {
        glColor4f(c.r, c.g, c.b, c.a * alpha[i]);
        glVertex2f(x0 + nx * off[i], y0 + ny * off[i]);
        glVertex2f(x1 + nx * off[i], y1 + ny * off[i]);
    }
    glEnd();
}
// Geglaettetes gefuelltes Dreieck (Griffe, Play-Symbol).
inline void triangle(float ax, float ay, float bx, float by, float cx, float cy, Col c) {
    color(c);
    glBegin(GL_TRIANGLES);
    glVertex2f(ax, ay); glVertex2f(bx, by); glVertex2f(cx, cy);
    glEnd();
    line(ax, ay, bx, by, 1.f, c); line(bx, by, cx, cy, 1.f, c); line(cx, cy, ax, ay, 1.f, c);
}
// Pfeil fuer Akkordeon-Titel: zu = nach rechts, offen = nach unten.
inline void chevron(float cx, float cy, bool open, Col c) {
    if (open) { line(cx - 4.f, cy - 2.f, cx, cy + 2.5f, 1.6f, c); line(cx, cy + 2.5f, cx + 4.f, cy - 2.f, 1.6f, c); }
    else      { line(cx - 2.f, cy - 4.f, cx + 2.5f, cy, 1.6f, c); line(cx + 2.5f, cy, cx - 2.f, cy + 4.f, 1.6f, c); }
}
// Kreisring-Segment mit geglaetteten Radialkanten (Pie-Menue, Ringregler).
inline void arc(float cx, float cy, float rIn, float rOut, float start, float sweep, int steps, Col c) {
    if (rOut <= rIn || c.a <= 0.f) return;
    const float radii[4] = {rIn - .5f, rIn + .5f, rOut - .5f, rOut + .5f};
    const float alpha[4] = {0.f, 1.f, 1.f, 0.f};
    for (int band = 0; band < 3; ++band) {
        glBegin(GL_TRIANGLE_STRIP);
        for (int k = 0; k <= steps; ++k) {
            const float a = start + sweep * float(k) / float(steps), ca = std::cos(a), sa = std::sin(a);
            glColor4f(c.r, c.g, c.b, c.a * alpha[band]);
            glVertex2f(cx + ca * radii[band], cy + sa * radii[band]);
            glColor4f(c.r, c.g, c.b, c.a * alpha[band + 1]);
            glVertex2f(cx + ca * radii[band + 1], cy + sa * radii[band + 1]);
        }
        glEnd();
    }
}
// Weicher Radialschatten ausserhalb eines Kreises.
inline void radial_glow(float cx, float cy, float r, float spread, Col c) {
    const int seg = 72;
    glBegin(GL_TRIANGLE_STRIP);
    for (int i = 0; i <= seg; ++i) {
        const float a = float(i) * 6.2831853f / float(seg), ca = std::cos(a), sa = std::sin(a);
        glColor4f(c.r, c.g, c.b, c.a); glVertex2f(cx + ca * r, cy + sa * r);
        glColor4f(c.r, c.g, c.b, 0.f); glVertex2f(cx + ca * (r + spread), cy + sa * (r + spread));
    }
    glEnd();
}
inline bool inside(float px, float py, float x, float y, float w, float h) {
    return px >= x && px <= x + w && py >= y && py <= y + h;
}
} // namespace ui
