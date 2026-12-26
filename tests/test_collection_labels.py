import unittest
import html

import app
from catalogs import GIFT_CATALOG
from i18n import localize_text_nodes


class CollectionLabelsTest(unittest.TestCase):
    def test_all_collectible_labels_and_progress(self):
        cards = ['<div class="item-rail">', '<h2>Міфічна речі</h2>',
                 '<p><strong>15 з 64</strong> речей зібрано (23%)</p>']
        for field in app.ITEM_FIELDS:
            for key in app.ITEM_RARITY[field]:
                name = html.escape(dict(app.AVATAR_OPTIONS[field])[key])
                cards.append(f'<span class="item-icon"></span><strong>{name}</strong>')
        original = ''.join(cards) + '</div>'
        translated = localize_text_nodes(original, 'en')
        self.assertNotRegex(translated, '[а-яА-Яіїєґ]')
        self.assertIn('<strong>15 of 64</strong> items collected (23%)', translated)
        self.assertIn('<strong>City balcony</strong>', translated)
        self.assertNotIn('<strong>Café</strong>', translated)
        self.assertIn('<h2>Міфічні речі</h2>', localize_text_nodes(original, 'uk'))
        self.assertIn('15 з 64', localize_text_nodes(original, 'uk'))

    def test_catalog_and_profile_keep_user_text_and_values(self):
        options = ['<select name="gift_key"><optgroup label="Рідкісна">']
        for key, item in GIFT_CATALOG.items():
            options.append(f'<option value="{key}">{item["emoji"]} {html.escape(item["label"])}'
                           f' — {item["price"]} (автору 4)</option>')
        block = ''.join(options) + '</optgroup></select>'
        result = localize_text_nodes(block, 'en')
        self.assertIn('label="Rare"', result)
        for key, item in GIFT_CATALOG.items():
            self.assertIn(f'value="{key}">{item["emoji"]} {html.escape(item["label_en"])}'
                          f' — {item["price"]} (creator gets 4)', result)
        content = ('<div class="screen-head world-head"><span class="balance-pill">'
                   '<svg></svg>Студія</span></div><p>Студія</p><p>Кільце світанку</p>')
        result = localize_text_nodes(content, 'en')
        self.assertIn('</svg>Studio</span>', result)
        self.assertIn('<p>Студія</p><p>Кільце світанку</p>', result)

    def test_group_counts_and_edition(self):
        stamp = '<span class="slide-meta">@mira · 1 хв</span><p>1 хв</p>'
        self.assertIn('@mira · 1 min</span><p>1 хв</p>', localize_text_nodes(stamp, 'en'))
        group = '<span class="muted">/art · 2 учасники · 1 допис · ви учасник · </span>'
        self.assertIn('/art · 2 members · 1 post · Joined · ', localize_text_nodes(group, 'en'))
        listing = ('<div class="item-card market-card"><strong>Захід сонця</strong>'
                   '<span class="muted market-meta">Тираж 3/20 · роялті 5%</span></div>')
        localized = localize_text_nodes(listing, 'en')
        self.assertIn('<strong>Захід сонця</strong>', localized)
        self.assertIn('Edition 3/20 · royalties 5%', localized)

    def test_infinity_tops_keep_keys_and_user_text(self):
        for key, english in (("orysa_loop", "Orysa Loop T-shirt"),
                             ("orysa_pulse", "Orysa Pulse hoodie"),
                             ("orysa_grid", "Orysa Grid shirt")):
            label = dict(app.AVATAR_OPTIONS["top"])[key]
            tag = f'<button data-avatar-field="top" data-avatar-value="{key}">'
            markup = f"{tag}{label}</button><p>{label}</p>"
            self.assertEqual(localize_text_nodes(markup, "en"), f"{tag}{english}</button><p>{label}</p>")
            self.assertEqual(localize_text_nodes(markup, "uk"), markup)

    def test_wardrobe_keeps_lock_and_item_key(self):
        button = ('<button data-avatar-field="top" data-avatar-value="hoodie" data-locked="1" '
                  'title="Рідкісна річ — ще не у вашій колекції">Худі (замкнено)</button>')
        result = localize_text_nodes(button, "en")
        self.assertIn('data-avatar-value="hoodie" data-locked="1"', result)
        self.assertIn('Rare item — not in your collection yet', result)
        self.assertIn('>Hoodie (locked)</button>', result)
        self.assertEqual(localize_text_nodes(button, "uk"), button)

    def test_poses_translate_only_in_wardrobe_controls(self):
        for key, label in app.AVATAR_OPTIONS["pose"]:
            escaped = html.escape(label)
            button = f'<button data-avatar-field="pose" data-avatar-value="{key}">{escaped}</button>'
            with self.subTest(pose=key):
                self.assertNotRegex(localize_text_nodes(button, "en"), "[а-яА-Яіїєґ]")
                self.assertEqual(localize_text_nodes(button, "uk"), button)
        self.assertEqual(localize_text_nodes("<p>Танцює</p>", "en"), "<p>Танцює</p>")
