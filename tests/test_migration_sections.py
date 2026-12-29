"""Tests for vanjaro_cli.migration.sections section classification.

Each test feeds the extractor a small HTML fragment, extracts sections, and
asserts on the resulting ``type`` and ``template`` fields. These tests
exercise the heuristic ladder in ``_classify_section`` end-to-end through
the public ``extract_sections`` API.
"""

from __future__ import annotations

from vanjaro_cli.migration.sections import (
    TEMPLATE_MAP,
    collect_image_urls,
    extract_global_element,
    extract_sections,
    is_builder_pane,
)

BASE_URL = "https://example.com/"


def _wrap(body_html: str) -> str:
    return f"<!doctype html><html><body><main>{body_html}</main></body></html>"


def test_classifies_contact_form_section():
    """A section with a real <form> should classify as 'contact'."""
    html = _wrap(
        """
        <section>
          <h2>Get In Touch</h2>
          <p>Send us a message.</p>
          <form>
            <input type="text" name="name">
            <input type="email" name="email">
            <textarea name="message"></textarea>
            <button type="submit">Send</button>
          </form>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    assert sections[0]["type"] == "contact"
    assert sections[0]["template"] == TEMPLATE_MAP["contact"]


def test_contact_form_class_with_inputs_outside_form():
    """A contact-classed section with input fields (no <form>) still classifies."""
    html = _wrap(
        """
        <section class="contact-section">
          <h2>Reach Us</h2>
          <input type="email" placeholder="your@email.com">
          <button>Subscribe</button>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] == "contact"


def test_empty_form_wrapper_does_not_match_contact():
    """An empty <form> with no inputs should not be misclassified as contact."""
    html = _wrap(
        """
        <section>
          <h2>Newsletter Signup</h2>
          <p>Coming soon.</p>
          <form></form>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] != "contact"


def test_classifies_image_gallery_section():
    """≥3 anchor-wrapped images should classify as 'gallery'."""
    html = _wrap(
        """
        <section>
          <h2>My Work</h2>
          <a href="/img/shot-1-full.jpg"><img src="/img/shot-1.jpg" alt="Shot 1"></a>
          <a href="/img/shot-2-full.jpg"><img src="/img/shot-2.jpg" alt="Shot 2"></a>
          <a href="/img/shot-3-full.jpg"><img src="/img/shot-3.jpg" alt="Shot 3"></a>
          <a href="/img/shot-4-full.jpg"><img src="/img/shot-4.jpg" alt="Shot 4"></a>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["type"] == "gallery"
    assert sections[0]["template"] == TEMPLATE_MAP["gallery"]


def test_two_anchor_images_do_not_match_gallery():
    """Below the ≥3 threshold, anchor-wrapped images should not classify as gallery."""
    html = _wrap(
        """
        <section>
          <h2>Featured</h2>
          <a href="/a.jpg"><img src="/a-thumb.jpg"></a>
          <a href="/b.jpg"><img src="/b-thumb.jpg"></a>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] != "gallery"


def test_classifies_blog_card_grid_with_read_more_links():
    """≥3 children with image + heading + 'Read More' should classify as blog_cards."""
    html = _wrap(
        """
        <section>
          <h2>Recent Posts</h2>
          <article>
            <img src="/post-1.jpg">
            <h3>Post One</h3>
            <p>An excerpt for post one.</p>
            <a href="/post/1">Read More</a>
          </article>
          <article>
            <img src="/post-2.jpg">
            <h3>Post Two</h3>
            <p>An excerpt for post two.</p>
            <a href="/post/2">Read More</a>
          </article>
          <article>
            <img src="/post-3.jpg">
            <h3>Post Three</h3>
            <p>An excerpt for post three.</p>
            <a href="/post/3">Read More</a>
          </article>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["type"] == "blog_cards"
    assert sections[0]["template"] == TEMPLATE_MAP["blog_cards"]


def test_blog_cards_continue_reading_phrase_also_matches():
    """Variant phrasing 'Continue reading' should still match blog_cards."""
    html = _wrap(
        """
        <section>
          <article>
            <img src="/p1.jpg"><h3>One</h3><a href="/1">Continue reading</a>
          </article>
          <article>
            <img src="/p2.jpg"><h3>Two</h3><a href="/2">Continue reading</a>
          </article>
          <article>
            <img src="/p3.jpg"><h3>Three</h3><a href="/3">Continue reading</a>
          </article>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] == "blog_cards"


def test_feature_cards_without_read_more_still_match_cards_not_blog_cards():
    """Cards with images and headings but no Read More should classify as plain cards."""
    html = _wrap(
        """
        <section>
          <div>
            <img src="/icon-1.svg"><h3>Speed</h3><p>Fast.</p>
          </div>
          <div>
            <img src="/icon-2.svg"><h3>Safety</h3><p>Secure.</p>
          </div>
          <div>
            <img src="/icon-3.svg"><h3>Simplicity</h3><p>Easy.</p>
          </div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] == "cards"


def test_classifies_bio_about_split_layout():
    """One image + heading + multiple paragraphs should classify as bio."""
    html = _wrap(
        """
        <section>
          <img src="/headshot.jpg" alt="Founder portrait">
          <h2>About the Founder</h2>
          <p>Started the company in 2015 after a decade in industry.</p>
          <p>Believes great design changes the way customers feel about a brand.</p>
          <p>Lives in Philadelphia with her dog.</p>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["type"] == "bio"
    assert sections[0]["template"] == TEMPLATE_MAP["bio"]


def test_bio_does_not_match_when_too_many_images():
    """Sections with many images should NOT classify as bio (gallery/cards covers them)."""
    html = _wrap(
        """
        <section>
          <h2>Our Team</h2>
          <p>Meet the people behind the work.</p>
          <p>Designers, developers, and strategists.</p>
          <img src="/p1.jpg"><img src="/p2.jpg"><img src="/p3.jpg">
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] != "bio"


def test_existing_hero_classification_still_works():
    """Regression: original hero detection (first + heading + button) is intact."""
    html = _wrap(
        """
        <section>
          <h1>Welcome</h1>
          <p>Build great sites.</p>
          <a class="btn" href="/start">Get Started</a>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] == "hero"


def test_existing_testimonial_classification_still_works():
    """Regression: blockquote testimonial detection is intact."""
    html = _wrap(
        """
        <section>
          <h2>What clients say</h2>
          <blockquote>"Best vendor we've ever used."</blockquote>
          <p>Happy Customer, ACME Corp</p>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] == "testimonial"


def test_classifier_ladder_priority_form_beats_cards():
    """A section with both a form AND ≥3 child blocks should classify as contact."""
    html = _wrap(
        """
        <section>
          <h2>Contact</h2>
          <div><h3>Email</h3></div>
          <div><h3>Phone</h3></div>
          <div><h3>Address</h3></div>
          <form><input type="email" name="email"></form>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] == "contact"


def test_extract_content_includes_list_items():
    """List items from <ul> and <ol> should appear in content.list_items."""
    html = _wrap(
        """
        <section>
          <h2>Quick Links</h2>
          <ul>
            <li>Home</li>
            <li>About</li>
            <li>Services</li>
          </ul>
          <ol>
            <li>Step One</li>
            <li>Step Two</li>
          </ol>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    list_items = sections[0]["content"]["list_items"]
    assert list_items == ["Home", "About", "Services", "Step One", "Step Two"]


def test_extract_content_skips_empty_list_items():
    """Empty <li> elements should be excluded from list_items."""
    html = _wrap(
        """
        <section>
          <h2>Links</h2>
          <ul>
            <li>Valid</li>
            <li>  </li>
            <li>Also Valid</li>
          </ul>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["content"]["list_items"] == ["Valid", "Also Valid"]


def test_extract_content_empty_list_items_when_no_lists():
    """Sections without lists should have an empty list_items array."""
    html = _wrap(
        """
        <section>
          <h1>Welcome</h1>
          <p>Build great sites.</p>
          <a class="btn" href="/start">Get Started</a>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["content"]["list_items"] == []


def test_extract_blockquotes():
    """Blockquotes should be extracted with text and citation."""
    html = _wrap(
        """
        <section>
          <h2>Testimonials</h2>
          <blockquote>
            Great service and fast delivery.
            <cite>Jane Doe</cite>
          </blockquote>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    blockquotes = sections[0]["content"]["blockquotes"]

    assert len(blockquotes) == 1
    assert blockquotes[0]["text"] == "Great service and fast delivery."
    assert blockquotes[0]["citation"] == "Jane Doe"


def test_extract_blockquote_without_citation():
    """Blockquotes without citation should have empty citation field."""
    html = _wrap(
        """
        <section>
          <h2>Quote</h2>
          <blockquote>Just a simple quote.</blockquote>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    bq = sections[0]["content"]["blockquotes"][0]
    assert bq["text"] == "Just a simple quote."
    assert bq["citation"] == ""


def test_extract_tables():
    """Tables should be extracted as arrays of rows."""
    html = _wrap(
        """
        <section>
          <h2>Pricing</h2>
          <table>
            <tr><th>Plan</th><th>Price</th></tr>
            <tr><td>Basic</td><td>$10/mo</td></tr>
            <tr><td>Pro</td><td>$25/mo</td></tr>
          </table>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    tables = sections[0]["content"]["tables"]

    assert len(tables) == 1
    assert tables[0][0] == ["Plan", "Price"]
    assert tables[0][1] == ["Basic", "$10/mo"]
    assert tables[0][2] == ["Pro", "$25/mo"]


def test_extract_videos_native():
    """Native video elements should be extracted with type=native."""
    html = _wrap(
        """
        <section>
          <h2>Demo</h2>
          <video src="/demo.mp4"></video>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    videos = sections[0]["content"]["videos"]

    assert len(videos) == 1
    assert videos[0]["type"] == "native"
    assert videos[0]["src"] == "https://example.com/demo.mp4"


def test_extract_videos_iframe_embed():
    """Iframe embeds (YouTube, Vimeo) should be extracted with type=embed."""
    html = _wrap(
        """
        <section>
          <h2>Watch</h2>
          <iframe src="https://www.youtube.com/embed/abc123"></iframe>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    videos = sections[0]["content"]["videos"]

    assert len(videos) == 1
    assert videos[0]["type"] == "embed"
    assert videos[0]["src"] == "https://www.youtube.com/embed/abc123"


def test_extract_video_source_element():
    """Video with <source> child should extract the source src."""
    html = _wrap(
        """
        <section>
          <h2>Video</h2>
          <video><source src="/clip.webm" type="video/webm"></video>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    videos = sections[0]["content"]["videos"]

    assert len(videos) == 1
    assert videos[0]["src"] == "https://example.com/clip.webm"


def test_extract_figure_with_caption():
    """Figure with figcaption should add caption to the image entry."""
    html = _wrap(
        """
        <section>
          <h2>Gallery</h2>
          <figure>
            <img src="/photo.jpg" alt="Sunset">
            <figcaption>A beautiful sunset over the lake.</figcaption>
          </figure>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    images = sections[0]["content"]["images"]

    # The img is extracted by the normal img loop, then figure loop adds caption
    sunset_img = [i for i in images if "photo.jpg" in i["src"]][0]
    assert sunset_img["caption"] == "A beautiful sunset over the lake."
    assert sunset_img["alt"] == "Sunset"


def test_extract_empty_new_content_types():
    """Sections without blockquotes/tables/videos should have empty arrays."""
    html = _wrap(
        """
        <section>
          <h1>Simple</h1>
          <p>Just text.</p>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    content = sections[0]["content"]
    assert content["blockquotes"] == []
    assert content["tables"] == []
    assert content["videos"] == []


def test_classifies_faq_with_details_elements():
    """3+ <details> elements should classify as faq."""
    html = _wrap(
        """
        <section>
          <h2>FAQ</h2>
          <details><summary>Question 1</summary><p>Answer 1</p></details>
          <details><summary>Question 2</summary><p>Answer 2</p></details>
          <details><summary>Question 3</summary><p>Answer 3</p></details>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] == "faq"
    assert sections[0]["template"] == TEMPLATE_MAP["faq"]


def test_classifies_faq_with_accordion_class():
    """Section with accordion class and 3+ children should classify as faq."""
    html = _wrap(
        """
        <section class="accordion">
          <div><h3>Q1</h3><p>A1</p></div>
          <div><h3>Q2</h3><p>A2</p></div>
          <div><h3>Q3</h3><p>A3</p></div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] == "faq"


def test_classifies_faq_with_accordion_item_children():
    """Children with accordion-item class should classify as faq."""
    html = _wrap(
        """
        <section>
          <h2>Questions</h2>
          <div class="accordion-item"><h3>Q1</h3><p>A1</p></div>
          <div class="accordion-item"><h3>Q2</h3><p>A2</p></div>
          <div class="accordion-item"><h3>Q3</h3><p>A3</p></div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] == "faq"


def test_two_details_do_not_match_faq():
    """Below the 3-element threshold, details should not classify as faq."""
    html = _wrap(
        """
        <section>
          <details><summary>Q1</summary><p>A1</p></details>
          <details><summary>Q2</summary><p>A2</p></details>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] != "faq"


def test_classifies_pricing_by_class_name():
    """Section with 'pricing' class should classify as pricing."""
    html = _wrap(
        """
        <section class="pricing-section">
          <h2>Our Plans</h2>
          <div><h3>Basic</h3><p>$10/mo</p></div>
          <div><h3>Pro</h3><p>$25/mo</p></div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] == "pricing"


def test_classifies_pricing_by_currency_symbols():
    """3+ children with currency+digit patterns should classify as pricing."""
    html = _wrap(
        """
        <section>
          <h2>Plans</h2>
          <div><h3>Starter</h3><span>$9</span><p>Basic features</p></div>
          <div><h3>Growth</h3><span>$29</span><p>More features</p></div>
          <div><h3>Enterprise</h3><span>$99</span><p>All features</p></div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] == "pricing"


def test_classifies_stats_by_digit_headings():
    """3+ children with mostly-digit headings should classify as stats."""
    html = _wrap(
        """
        <section>
          <div><h3>500+</h3><p>Clients Served</p></div>
          <div><h3>1,200</h3><p>Projects Completed</p></div>
          <div><h3>99%</h3><p>Satisfaction Rate</p></div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] == "stats"
    assert sections[0]["template"] == TEMPLATE_MAP["stats"]


def test_stats_needs_three_digit_blocks():
    """Two stat blocks should not classify as stats."""
    html = _wrap(
        """
        <section>
          <div><span>42</span><p>Employees</p></div>
          <div><span>7</span><p>Offices</p></div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] != "stats"


def test_classifier_ladder_priority_gallery_beats_cards():
    """A section with anchor-wrapped images should be gallery, not cards."""
    html = _wrap(
        """
        <section>
          <h2>Portfolio</h2>
          <a href="/1.jpg"><img src="/1-thumb.jpg" alt="Project 1"><h3>Project 1</h3></a>
          <a href="/2.jpg"><img src="/2-thumb.jpg" alt="Project 2"><h3>Project 2</h3></a>
          <a href="/3.jpg"><img src="/3-thumb.jpg" alt="Project 3"><h3>Project 3</h3></a>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] == "gallery"


# -- Responsive image extraction (srcset, <picture>) --


def test_extract_img_srcset_and_sizes():
    """img tags with srcset and sizes should capture those attributes."""
    html = _wrap(
        """
        <section>
          <h2>Hero</h2>
          <img src="/hero.jpg" alt="Hero"
               srcset="/hero-400.jpg 400w, /hero-800.jpg 800w"
               sizes="(max-width: 600px) 400px, 800px">
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    img = sections[0]["content"]["images"][0]

    assert img["src"] == "https://example.com/hero.jpg"
    assert img["srcset"] == "/hero-400.jpg 400w, /hero-800.jpg 800w"
    assert img["sizes"] == "(max-width: 600px) 400px, 800px"
    assert "https://example.com/hero-400.jpg" in img["srcset_urls"]
    assert "https://example.com/hero-800.jpg" in img["srcset_urls"]


def test_extract_img_without_srcset_has_no_srcset_key():
    """Plain img tags without srcset should not have srcset/sizes keys."""
    html = _wrap(
        """
        <section>
          <h2>Simple</h2>
          <img src="/photo.jpg" alt="Photo">
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    img = sections[0]["content"]["images"][0]

    assert "srcset" not in img
    assert "sizes" not in img
    assert "srcset_urls" not in img


def test_extract_picture_collapses_to_img_fallback():
    """A <picture> with an <img> fallback should yield exactly one entry."""
    html = _wrap(
        """
        <section>
          <h2>Responsive</h2>
          <picture>
            <source srcset="/hero.webp 1x, /hero@2x.webp 2x" type="image/webp">
            <source srcset="/hero.jpg 1x, /hero@2x.jpg 2x" type="image/jpeg">
            <img src="/hero.jpg" alt="Fallback">
          </picture>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    images = sections[0]["content"]["images"]

    assert len(images) == 1
    assert images[0]["src"] == "https://example.com/hero.jpg"
    assert images[0]["alt"] == "Fallback"
    assert images[0].get("role") != "picture_source"


def test_extract_picture_without_img_fallback_keeps_first_source():
    """A <picture> with no <img> fallback should keep one source entry."""
    html = _wrap(
        """
        <section>
          <h2>Responsive</h2>
          <picture>
            <source srcset="/hero.webp 1x, /hero@2x.webp 2x" type="image/webp">
            <source srcset="/hero.jpg 1x, /hero@2x.jpg 2x" type="image/jpeg">
          </picture>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    images = sections[0]["content"]["images"]

    assert len(images) == 1
    assert images[0]["role"] == "picture_source"
    assert images[0]["source_type"] == "image/webp"
    assert "https://example.com/hero.webp" in images[0]["srcset_urls"]


def test_extract_dedupes_repeated_image_src_within_section():
    """The same src repeated in one section should collapse to one entry."""
    html = _wrap(
        """
        <section>
          <h2>Partners</h2>
          <div><img src="/logo.png" alt="Logo"></div>
          <div><img src="/logo.png" alt="Logo"></div>
          <div><a href="/home"><img src="/logo.png" alt=""></a></div>
          <div><img src="/logo.png" alt="Logo"></div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    images = sections[0]["content"]["images"]

    assert len(images) == 1
    assert images[0]["src"] == "https://example.com/logo.png"
    assert images[0]["alt"] == "Logo"


def test_extract_dedupe_fills_missing_alt_from_later_duplicate():
    """A later duplicate with alt text should fill the kept entry's empty alt."""
    html = _wrap(
        """
        <section>
          <h2>Partners</h2>
          <img src="/logo.png" alt="">
          <img src="/logo.png" alt="Company logo">
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    images = sections[0]["content"]["images"]

    assert len(images) == 1
    assert images[0]["alt"] == "Company logo"


def test_extract_keeps_distinct_gallery_images():
    """Distinct gallery images must all survive dedupe."""
    html = _wrap(
        """
        <section>
          <h2>My Work</h2>
          <a href="/photo-1-full.jpg"><img src="/photo-1.jpg" alt="One"></a>
          <a href="/photo-2-full.jpg"><img src="/photo-2.jpg" alt="Two"></a>
          <a href="/photo-3-full.jpg"><img src="/photo-3.jpg" alt="Three"></a>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["type"] == "gallery"
    images = sections[0]["content"]["images"]
    assert [i["src"] for i in images] == [
        "https://example.com/photo-1.jpg",
        "https://example.com/photo-2.jpg",
        "https://example.com/photo-3.jpg",
    ]


def test_extract_keeps_same_image_in_two_sections():
    """Dedupe is per-section: a logo used in two sections stays in both."""
    html = _wrap(
        """
        <section>
          <h2>First</h2>
          <img src="/logo.png" alt="Logo">
        </section>
        <section>
          <h2>Second</h2>
          <img src="/logo.png" alt="Logo">
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 2
    for section in sections:
        assert [i["src"] for i in section["content"]["images"]] == [
            "https://example.com/logo.png"
        ]


def test_collect_image_urls_includes_srcset_urls():
    """collect_image_urls should include all srcset URLs in the manifest."""
    html = _wrap(
        """
        <section>
          <h2>Gallery</h2>
          <img src="/photo.jpg" alt="Photo"
               srcset="/photo-sm.jpg 400w, /photo-lg.jpg 800w">
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    urls = collect_image_urls(sections)

    assert "https://example.com/photo.jpg" in urls
    assert "https://example.com/photo-sm.jpg" in urls
    assert "https://example.com/photo-lg.jpg" in urls


# -- CSS background-image extraction --


def test_extract_background_image_from_inline_style():
    """Elements with background-image in inline style should add to images."""
    html = _wrap(
        """
        <section>
          <div style="background-image: url('/hero-bg.jpg'); height: 400px;">
            <h1>Welcome</h1>
          </div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    images = sections[0]["content"]["images"]

    bg_images = [i for i in images if i.get("role") == "background"]
    assert len(bg_images) == 1
    assert bg_images[0]["src"] == "https://example.com/hero-bg.jpg"


def test_extract_background_image_with_quotes():
    """background-image url() with double quotes should be parsed."""
    html = _wrap(
        """
        <section>
          <div style='background-image: url("/banner.png")'>
            <h2>Banner</h2>
          </div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    bg_images = [i for i in sections[0]["content"]["images"] if i.get("role") == "background"]

    assert len(bg_images) == 1
    assert bg_images[0]["src"] == "https://example.com/banner.png"


def test_extract_background_image_no_quotes():
    """background-image url() without quotes should be parsed."""
    html = _wrap(
        """
        <section>
          <div style="background-image: url(https://cdn.example.com/bg.jpg)">
            <h2>CDN Image</h2>
          </div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    bg_images = [i for i in sections[0]["content"]["images"] if i.get("role") == "background"]

    assert len(bg_images) == 1
    assert bg_images[0]["src"] == "https://cdn.example.com/bg.jpg"


def test_extract_background_image_deduplicates():
    """Duplicate background-image URLs within a section should appear once."""
    html = _wrap(
        """
        <section>
          <div style="background-image: url('/bg.jpg')">
            <div style="background-image: url('/bg.jpg')">
              <h2>Nested</h2>
            </div>
          </div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    bg_images = [i for i in sections[0]["content"]["images"] if i.get("role") == "background"]

    assert len(bg_images) == 1


def test_no_background_image_when_no_inline_styles():
    """Sections without inline styles should not have background role images."""
    html = _wrap(
        """
        <section>
          <h1>Plain</h1>
          <p>No background images here.</p>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    bg_images = [i for i in sections[0]["content"]["images"] if i.get("role") == "background"]

    assert len(bg_images) == 0


def test_collect_image_urls_includes_extracted_background_images():
    """collect_image_urls should include background-image URLs."""
    html = _wrap(
        """
        <section>
          <div style="background-image: url('/hero-bg.jpg')">
            <h1>Hero</h1>
            <img src="/logo.png" alt="Logo">
          </div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    urls = collect_image_urls(sections)

    assert "https://example.com/logo.png" in urls
    assert "https://example.com/hero-bg.jpg" in urls


# --- Header nav_items extraction ---


def _header_html(nav_markup: str) -> str:
    return f"<!doctype html><html><body><header>{nav_markup}</header></body></html>"


def test_header_extracts_flat_nav_items():
    """Top-level nav links become a flat nav_items list."""
    html = _header_html(
        """
        <nav>
          <ul>
            <li><a href="/">Home</a></li>
            <li><a href="/about">About</a></li>
            <li><a href="/contact">Contact</a></li>
          </ul>
        </nav>
        """
    )

    header = extract_global_element(html, BASE_URL, "header")

    assert header is not None
    nav_items = header["content"]["nav_items"]
    labels = [item["label"] for item in nav_items]
    assert labels == ["Home", "About", "Contact"]
    assert all(item["children"] == [] for item in nav_items)
    assert nav_items[1]["href"] == "https://example.com/about"


def test_header_extracts_nested_dropdown_as_children():
    """A <li> containing a nested <ul> produces a children array."""
    html = _header_html(
        """
        <nav>
          <ul>
            <li><a href="/services">Services</a>
              <ul>
                <li><a href="/services/web">Web Design</a></li>
                <li><a href="/services/seo">SEO</a></li>
              </ul>
            </li>
          </ul>
        </nav>
        """
    )

    nav_items = extract_global_element(html, BASE_URL, "header")["content"]["nav_items"]

    assert len(nav_items) == 1
    services = nav_items[0]
    assert services["label"] == "Services"
    assert len(services["children"]) == 2
    assert services["children"][0]["label"] == "Web Design"
    assert services["children"][1]["href"] == "https://example.com/services/seo"


def test_header_skips_hash_only_anchors():
    """Hash-only hrefs like #home aren't real pages and must be dropped."""
    html = _header_html(
        """
        <nav>
          <ul>
            <li><a href="#home">Home</a></li>
            <li><a href="/about">About</a></li>
            <li><a href="#contact">Contact</a></li>
          </ul>
        </nav>
        """
    )

    nav_items = extract_global_element(html, BASE_URL, "header")["content"]["nav_items"]

    labels = [item["label"] for item in nav_items]
    assert labels == ["About"]


def test_header_skips_protocol_links():
    """mailto:, tel:, and javascript: links are dropped from the nav tree."""
    html = _header_html(
        """
        <nav>
          <ul>
            <li><a href="mailto:hi@example.com">Email</a></li>
            <li><a href="tel:+15551234567">Call</a></li>
            <li><a href="javascript:void(0)">Do thing</a></li>
            <li><a href="/real-page">Real Page</a></li>
          </ul>
        </nav>
        """
    )

    nav_items = extract_global_element(html, BASE_URL, "header")["content"]["nav_items"]

    labels = [item["label"] for item in nav_items]
    assert labels == ["Real Page"]


def test_header_without_nav_returns_empty_nav_items():
    """A header with no <nav> element still returns nav_items=[]."""
    html = "<!doctype html><html><body><header><h1>Hi</h1></header></body></html>"

    header = extract_global_element(html, BASE_URL, "header")

    assert header["content"]["nav_items"] == []


def test_header_with_empty_nav_returns_empty_nav_items():
    """A <nav> with no <ul> returns nav_items=[]."""
    html = _header_html("<nav></nav>")

    header = extract_global_element(html, BASE_URL, "header")

    assert header["content"]["nav_items"] == []


def test_footer_does_not_get_nav_items():
    """Only headers get nav_items — footers keep the existing flat links list."""
    html = (
        "<!doctype html><html><body><footer>"
        "<nav><ul><li><a href='/privacy'>Privacy</a></li></ul></nav>"
        "</footer></body></html>"
    )

    footer = extract_global_element(html, BASE_URL, "footer")

    assert "nav_items" not in footer["content"]


# -- Per-card content rescoping --


def test_blog_cards_realign_heading_to_image_per_card():
    """Blog card sections should pair each heading with the image inside its own card.

    Regression: the cmw blog index had header logos and chamber-of-commerce
    images ahead of the blog cards in document order. The flat extractor put
    those images at positions 1-4 in ``images[]`` while the real blog card
    headings started at position 1 in ``headings[]``, so ``image_N`` for
    each card resolved to the wrong URL (all cards shared the site logo).
    """
    # The scenario: the source page wraps everything in a single <form> with
    # chrome imagery before the blog cards. The anchor-wrapped thumbnails on
    # the cards make the gallery classifier fire first (same as cmw's live
    # blog index), so the rescope must still find the per-card wrappers.
    html = _wrap(
        """
        <section>
          <img src="/site-logo.png" alt="Site Logo">
          <img src="/banner.jpg" alt="Site Banner">
          <article>
            <a href="/post/1"><img src="/post-1-featured.jpg" alt="Post 1"></a>
            <h2>Post One</h2>
            <p>Excerpt one.</p>
          </article>
          <article>
            <a href="/post/2"><img src="/post-2-featured.jpg" alt="Post 2"></a>
            <h2>Post Two</h2>
            <p>Excerpt two.</p>
          </article>
          <article>
            <a href="/post/3"><img src="/post-3-featured.jpg" alt="Post 3"></a>
            <h2>Post Three</h2>
            <p>Excerpt three.</p>
          </article>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    content = sections[0]["content"]
    assert content["headings"] == ["Post One", "Post Two", "Post Three"]
    assert [img["src"] for img in content["images"]] == [
        "https://example.com/post-1-featured.jpg",
        "https://example.com/post-2-featured.jpg",
        "https://example.com/post-3-featured.jpg",
    ]
    assert content["paragraphs"] == ["Excerpt one.", "Excerpt two.", "Excerpt three."]


def test_feature_cards_realign_per_card_with_sibling_img_and_heading():
    """Feature cards with sibling img/heading inside each card wrapper should align."""
    html = _wrap(
        """
        <section>
          <h1>Page Title</h1>
          <img src="/site-logo.png" alt="Logo">
          <div class="features">
            <div>
              <img src="/speed.svg"><h3>Speed</h3><p>Fast.</p>
            </div>
            <div>
              <img src="/safety.svg"><h3>Safety</h3><p>Secure.</p>
            </div>
            <div>
              <img src="/simplicity.svg"><h3>Simplicity</h3><p>Easy.</p>
            </div>
          </div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    content = sections[0]["content"]
    assert content["headings"] == ["Speed", "Safety", "Simplicity"]
    assert [img["src"] for img in content["images"]] == [
        "https://example.com/speed.svg",
        "https://example.com/safety.svg",
        "https://example.com/simplicity.svg",
    ]


def test_anchor_gallery_preserves_section_intro_over_image_alts():
    """A pure image gallery keeps its section heading + intro, not image alts.

    The gallery's only real text is the section's own heading and description
    (a service page: 'Lighting' + a paragraph above a photo grid). Image alt
    text must not masquerade as per-card titles, and the description must
    survive — only the image list is rebuilt to drop chrome.
    """
    html = _wrap(
        """
        <section>
          <h2>Lighting</h2>
          <p>Landscape lighting changes the way people see your property at night.</p>
          <a href="/full-1.jpg"><img src="/thumb-1.jpg" alt="Lighting Gallery - 1"></a>
          <a href="/full-2.jpg"><img src="/thumb-2.jpg" alt="Lighting Gallery - 2"></a>
          <a href="/full-3.jpg"><img src="/thumb-3.jpg" alt="Lighting Gallery - 3"></a>
          <a href="/full-4.jpg"><img src="/thumb-4.jpg" alt="Lighting Gallery - 4"></a>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["type"] == "gallery"
    content = sections[0]["content"]
    assert [img["src"] for img in content["images"]] == [
        "https://example.com/thumb-1.jpg",
        "https://example.com/thumb-2.jpg",
        "https://example.com/thumb-3.jpg",
        "https://example.com/thumb-4.jpg",
    ]
    assert content["headings"] == ["Lighting"]
    assert "Landscape lighting changes" in content["paragraphs"][0]
    # image alt text must NOT become headings
    assert not any("Gallery -" in h for h in content["headings"])


def test_rescoping_only_applies_to_card_like_section_types():
    """Non-card sections (e.g. bio) should keep the flat extraction untouched."""
    html = _wrap(
        """
        <section>
          <img src="/headshot.jpg" alt="Founder">
          <h2>About the Founder</h2>
          <p>Started the company in 2015.</p>
          <p>Designs for clients across the country.</p>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["type"] == "bio"
    content = sections[0]["content"]
    # Flat extraction preserved — single image, single heading, two paragraphs
    assert len(content["images"]) == 1
    assert content["images"][0]["src"] == "https://example.com/headshot.jpg"


def test_blog_cards_without_per_card_buttons_preserve_alignment():
    """Cards missing button slots emit None placeholders so remaining buttons stay aligned.

    Card 1 has no button, card 2 has "Read More". The overrides mapper must
    still associate the button with card 2 (button_2), not card 1, so the
    template doesn't render a stray "Read More" on the first post card.
    """
    # Preceding hero section prevents the cards section from being is_first,
    # which would otherwise trigger the hero classifier and skip card rescoping.
    html = _wrap(
        """
        <section>
          <h1>Welcome</h1>
          <a class="btn" href="/start">Get Started</a>
        </section>
        <section>
          <article>
            <img src="/p1.jpg"><h3>Post One</h3><p>No button here.</p>
          </article>
          <article>
            <img src="/p2.jpg"><h3>Post Two</h3><p>Has a button.</p>
            <a class="btn" href="/post/2">Read More</a>
          </article>
          <article>
            <img src="/p3.jpg"><h3>Post Three</h3><p>Also no button.</p>
          </article>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[1]["type"] == "cards"
    buttons = sections[1]["content"]["buttons"]
    assert buttons[0] is None
    assert buttons[1] == {
        "text": "Read More",
        "href": "https://example.com/post/2",
    }
    assert buttons[2] is None


# ---------------------------------------------------------------------------
# A card-shaped grid is not the same kind of thing as a card grid
# ---------------------------------------------------------------------------


def _card_grid(section_heading: str, cards: list[tuple[str, str]]) -> str:
    """A grid whose cards carry nothing but a picture, a name and a line.

    This is the shape a person grid, a post grid and a feature grid all share,
    so the section heading is the only thing telling them apart.
    """

    blocks = "".join(
        f'<div class="col"><img src="/{index}.jpg"><h3>{title}</h3><p>{body}</p></div>'
        for index, (title, body) in enumerate(cards, start=1)
    )
    heading = f"<h2>{section_heading}</h2>" if section_heading else ""
    return _wrap(
        "<section><h1>Welcome</h1><a class='btn' href='/x'>Go</a></section>"
        f"<section>{heading}<div class='row'>{blocks}</div></section>"
    )


def test_a_grid_the_section_calls_instructors_is_a_team_grid():
    """Nothing in these cards says "person" — no link, no date, no excerpt. The
    section's own heading is the only evidence, and it is enough."""

    html = _card_grid(
        "MEET THE INSTRUCTORS",
        [("Julia", "Guitar and Ukelele"), ("Ben", "Trombone"), ("Jahn", "Instructor")],
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[1]["type"] == "team"


def test_a_grid_the_section_calls_blogs_is_a_post_grid():
    html = _card_grid(
        "BLOGS",
        [("First title", "Music"), ("Second title", "Music"), ("Third title", "Music")],
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[1]["type"] == "blog_cards"


def test_a_grid_whose_heading_names_nothing_stays_a_card_grid():
    html = _card_grid(
        "MOST POPULAR CLASSES",
        [("Prelude", "Age 0-5"), ("Symphony", "All ages"), ("Finale", "Adults")],
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[1]["type"] == "cards"


def test_a_card_title_never_names_the_section():
    """With no heading of its own, the section's first heading belongs to the
    first card — and a post titled "Post One" would name the whole grid."""

    html = _card_grid(
        "",
        [("Post One", "No button."), ("Post Two", "Nor here."), ("Post Three", "Nor here.")],
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[1]["type"] == "cards"


def test_a_headless_grid_of_dated_cards_is_a_post_grid():
    """A blog listing routinely has no heading — the grid is the whole section —
    so the heading rule has nothing to read. Its cards answer for themselves:
    every one carries a publication date, which a feature card does not."""

    html = _card_grid(
        "",
        [
            ("Platform Options for Your Website", "Nov 13, 2017"),
            ("It's Time to Get Serious About Security", "Sep 21, 2017"),
            ("5 Signs Your Website Is Boring", "Aug 2, 2017"),
        ],
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[1]["type"] == "blog_cards"


def test_a_headless_grid_of_described_cards_is_still_a_card_grid():
    """The date is the whole signal. Cards carrying a line of description are
    features, and calling them posts would route them away from their template."""

    html = _card_grid(
        "",
        [
            ("Strategy", "Align the team around a practical plan."),
            ("Design", "Shape accessible experiences people trust."),
            ("Build", "Deliver maintainable systems that last."),
        ],
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[1]["type"] == "cards"


def test_a_month_and_year_alone_is_not_a_publication_date():
    """Narrow on purpose: "Nov 2017" reads as a period a feature might cover,
    not the day a post went out."""

    html = _card_grid(
        "",
        [("Winter programme", "Nov 2017"), ("Spring programme", "Mar 2018"), ("Summer", "Jun 2018")],
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[1]["type"] == "cards"


def test_one_dated_card_among_many_does_not_make_a_post_grid():
    """A single card mentioning a date is a coincidence. The claim is that the
    grid is a listing, and that needs most of it to be dated."""

    html = _card_grid(
        "",
        [
            ("Strategy", "Align the team around a practical plan."),
            ("Design", "Shape accessible experiences people trust."),
            ("Our 2017 retrospective", "Nov 13, 2017"),
        ],
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[1]["type"] == "cards"


def test_a_named_heading_still_wins_over_the_cards_dates():
    """The section's own word for itself outranks an inference from its items."""

    html = _card_grid(
        "MEET THE INSTRUCTORS",
        [("Julia", "Nov 13, 2017"), ("Ben", "Sep 21, 2017"), ("Jahn", "Aug 2, 2017")],
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[1]["type"] == "team"


def test_a_team_grid_reaches_the_team_template_and_keeps_its_kind():
    """The point of the classification: `team-member-grid-4up` declares repeat
    kind `person` and section role `team_grid`, and nothing from HTML could
    reach either before."""

    from vanjaro_cli.design.html_adapter import _REPEAT_KIND_BY_TYPE, _ROLE_BY_LEGACY_TYPE

    assert _ROLE_BY_LEGACY_TYPE["team"] == "team_grid"
    assert _REPEAT_KIND_BY_TYPE["team"] == "team_member"


# ---------------------------------------------------------------------------
# Wrapper descent (_top_level_sections via extract_sections)
# ---------------------------------------------------------------------------


def test_webforms_form_wrapper_yields_per_section_output():
    """ASP.NET pages wrap the whole body in <form>; sections must still split."""
    html = (
        "<!doctype html><html><body>"
        '<form id="Form" method="post">'
        '<input type="hidden" name="__VIEWSTATE" value="x">'
        '<div class="page-wrap">'
        "<section><h1>Big Welcome</h1><p>Intro paragraph.</p>"
        '<a class="btn" href="/start">Start</a></section>'
        "<section><h2>Get In Touch</h2><form><input type=\"text\" name=\"name\">"
        '<input type="email" name="email"><textarea name="m"></textarea>'
        "<button type=\"submit\">Send</button></form></section>"
        "</div></form></body></html>"
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 2
    assert sections[0]["type"] == "hero"
    assert sections[1]["type"] == "contact"


def test_deep_single_wrapper_chain_descends_to_content():
    """div > div > main chains collapse to the real section list."""
    html = (
        "<!doctype html><html><body><div><div>"
        "<section><h1>Hello There</h1><p>One.</p><a class=\"btn\" href=\"/go\">Go</a></section>"
        "<section><h2>Stats</h2><p>10+ years</p><p>200 clients</p><p>99% uptime</p></section>"
        "</div></div></body></html>"
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) >= 2
    assert sections[0]["type"] == "hero"


def test_page_header_and_footer_sections_are_excluded():
    """In-page chrome is supplied by global block wrapping — never as sections."""
    html = _wrap(
        """
        <header><img src="/logo.png" alt="Logo"><nav><a href="/a">A</a></nav></header>
        <section><h1>Main Headline</h1><p>Body text here.</p>
        <a class="btn" href="/cta">CTA</a></section>
        <footer><p>© 2026 Example</p><a href="/privacy">Privacy</a></footer>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    assert sections[0]["type"] == "hero"


def test_dnn_chrome_siblings_with_dominant_content_pane():
    """DNN layout: header/footer siblings + one content pane holding all the
    real sections. The pane must split; chrome must be excluded."""
    html = (
        "<!doctype html><html><body>"
        '<form id="Form"><div class="aspNetHidden">'
        '<input type="hidden" name="__VIEWSTATE" value="x"></div>'
        '<div class="dnngo-main"><div id="dnn_wrapper">'
        '<header class="header_bg"><img src="/logo.png" alt="Logo">'
        '<nav><a href="/a">A</a><a href="/b">B</a></nav></header>'
        '<section id="dnn_content">'
        '<div class="TopOutPane"><h1>Welcome to the Site</h1>'
        "<p>We build great websites for you.</p>"
        '<a class="btn" href="/start">Get Started</a></div>'
        '<div class="dnn_layout clearfix"><h2>Our Prices</h2>'
        "<p>$99 Website Only plan with hosting.</p>"
        "<p>$249 Branding Package with logo design.</p>"
        "<p>$10 monthly maintenance plan included.</p></div>"
        "</section>"
        '<footer class="footer_box"><p>© 2026 Example Co</p></footer>'
        "</div></div></form></body></html>"
    )

    sections = extract_sections(html, BASE_URL)

    types = [s["type"] for s in sections]
    assert "header" not in types and "footer" not in types
    assert len(sections) == 2
    assert sections[0]["type"] == "hero"
    assert "Welcome to the Site" in sections[0]["content"]["headings"]
    assert "Our Prices" in sections[1]["content"]["headings"]


# ---------------------------------------------------------------------------
# Section background extraction
# ---------------------------------------------------------------------------

SECTION_BG_CSS = """
.dark-band { background-color: #640f0d; color: #ffffff; }
.btn { background: #20a3f0; }
"""


def test_css_background_resolves_onto_section():
    html = _wrap(
        """
        <section class="dark-band">
          <h2>Get started on your website today!</h2>
          <p>Call us now to begin.</p>
          <a class="btn" href="/contact">Contact</a>
        </section>
        <section>
          <h2>Plain Section</h2><p>No background here.</p>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL, css_text=SECTION_BG_CSS)

    assert sections[0]["content"]["background_color"] == "#640f0d"
    assert sections[0]["content"]["text_color"] == "#ffffff"
    assert "background_color" not in sections[1]["content"]


def test_button_background_does_not_leak_to_section():
    html = _wrap(
        """
        <section>
          <h2>Heading Here</h2><p>Some content text for this section.</p>
          <a class="btn" href="/go">Go</a>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL, css_text=SECTION_BG_CSS)

    assert "background_color" not in sections[0]["content"]


def test_inline_style_background_wins():
    html = _wrap(
        """
        <section style="background-color: #111111">
          <h2>Inline Styled</h2><p>Content.</p>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL, css_text=SECTION_BG_CSS)

    assert sections[0]["content"]["background_color"] == "#111111"


def test_background_on_inner_band_wrapper_is_found():
    """Backgrounds often sit on an inner full-width band div, not the pane."""
    html = _wrap(
        """
        <div class="pane">
          <div class="dark-band">
            <h2>Banded Content</h2><p>Lots of text living inside the band.</p>
          </div>
        </div>
        <section><h2>Sibling</h2><p>Keeps this from being one section.</p></section>
        """
    )

    sections = extract_sections(html, BASE_URL, css_text=SECTION_BG_CSS)

    banded = next(s for s in sections if "Banded Content" in s["content"]["headings"])
    assert banded["content"]["background_color"] == "#640f0d"


def test_white_and_transparent_backgrounds_are_dropped():
    """Page-default backgrounds add style noise without visual value."""
    css = ".pane { background: #FFF; } .clear { background-color: transparent; }"
    html = _wrap(
        """
        <div class="pane"><h2>White Pane</h2><p>Content text.</p></div>
        <div class="clear"><h2>Clear Pane</h2><p>More text.</p></div>
        """
    )

    sections = extract_sections(html, BASE_URL, css_text=css)

    for section in sections:
        assert "background_color" not in section["content"]


def test_rendered_dom_attributes_resolve_backgrounds_and_image():
    """Rendered crawls stamp data-migrate-* attrs directly — no CSS needed."""
    html = _wrap(
        """
        <section data-migrate-bg="rgb(100, 15, 13)" data-migrate-color="rgb(255, 255, 255)"
                 data-migrate-bg-image="/images/blueprint.jpg">
          <h2>Each Website Includes</h2><p>Checklist content here.</p>
        </section>
        <section data-migrate-bg="rgb(255, 255, 255)">
          <h2>White Section</h2><p>Default background must be dropped.</p>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["content"]["background_color"] == "rgb(100, 15, 13)"
    assert sections[0]["content"]["text_color"] == "rgb(255, 255, 255)"
    assert sections[0]["content"]["background_image"] == "https://example.com/images/blueprint.jpg"
    assert "background_color" not in sections[1]["content"]


def test_collect_image_urls_includes_background_images():
    sections = [
        {"content": {"images": [{"src": "https://example.com/a.jpg"}],
                     "background_image": "https://example.com/band.jpg"}},
    ]

    urls = collect_image_urls(sections)

    assert "https://example.com/band.jpg" in urls


def test_dominance_ignores_chrome_text_in_denominator():
    """Rendered DOMs duplicate nav text in mobile menus; chrome text must not
    keep the content pane below the expansion threshold."""
    nav_links = "".join(f'<a href="/p{i}">Menu Item Number {i}</a>' for i in range(20))
    html = (
        "<!doctype html><html><body><div><div>"
        f'<header class="header_bg"><img src="/logo.png" alt="L"><nav>{nav_links}</nav></header>'
        f'<div class="mobile_header visible-xs">{nav_links}</div>'
        '<section id="dnn_content">'
        '<div class="TopOutPane"><h1>Welcome Headline</h1><p>Intro paragraph text.</p>'
        '<a class="btn" href="/go">Go</a></div>'
        '<div class="dnn_layout clearfix"><h2>Second Band</h2><p>More content text.</p></div>'
        "</section>"
        '<footer class="footer_box"><p>© 2026</p></footer>'
        "</div></div></body></html>"
    )

    sections = extract_sections(html, BASE_URL)

    types = [s["type"] for s in sections]
    assert "header" not in types and "footer" not in types
    assert len(sections) == 2
    assert "Welcome Headline" in sections[0]["content"]["headings"]
    assert "Second Band" in sections[1]["content"]["headings"]


def test_js_injected_body_siblings_do_not_block_descent():
    """Offcanvas menus injected at body level defeat the single-wrapper chain;
    the dominant form must still unwrap down to the real sections."""
    html = (
        "<!doctype html><html><body>"
        '<div class="mobile_menu mm-menu"><a href="/a">A</a><a href="/b">B</a></div>'
        '<form id="Form" class="mm-page">'
        '<div class="dnngo-main"><div id="dnn_wrapper">'
        '<header class="header_bg"><img src="/logo.png" alt="L"></header>'
        '<section id="dnn_content">'
        '<div class="TopOutPane"><h1>Main Headline</h1><p>Intro text here.</p>'
        '<a class="btn" href="/go">Go</a></div>'
        '<div class="dnn_layout clearfix"><h2>Second Band</h2><p>Band content text.</p></div>'
        "</section>"
        '<footer class="footer_box"><p>© 2026</p></footer>'
        "</div></div></form>"
        '<div id="overlay_right">x</div>'
        "</body></html>"
    )

    sections = extract_sections(html, BASE_URL)

    headings = [h for s in sections for h in s["content"].get("headings", [])]
    assert "Main Headline" in headings
    assert "Second Band" in headings
    types = [s["type"] for s in sections]
    assert "header" not in types and "footer" not in types


# ---------------------------------------------------------------------------
# _find_sibling_card_group: deep card grids under CMS wrapper markup
# ---------------------------------------------------------------------------


def test_deeply_nested_image_heading_grid_classifies_as_gallery():
    """Same-class sibling blocks with img + heading buried under module chrome."""
    items = "".join(
        f'<div class="element sc-element"><img src="/work/{n}.jpg" alt="">'
        f"<h4>Project {n}</h4></div>"
        for n in range(1, 5)
    )
    html = _wrap(
        f"""
        <section>
          <div class="DnnModule"><div class="contentpane">
            <div class="portfolio-grid">{items}</div>
          </div></div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    assert sections[0]["type"] == "gallery"
    content = sections[0]["content"]
    assert content["headings"] == [f"Project {n}" for n in range(1, 5)]
    assert [i["src"] for i in content["images"]] == [
        f"{BASE_URL}work/{n}.jpg" for n in range(1, 5)
    ]


def test_imageless_icon_card_row_classifies_as_cards():
    """Icon-font feature columns (heading + text, no <img>) are still cards."""
    cols = "".join(
        f'<div class="col-sm-4 sc-elem"><i class="icon-star"></i>'
        f"<h3>Benefit {n}</h3><p>Why benefit {n} matters.</p></div>"
        for n in range(1, 4)
    )
    html = _wrap(
        f"""
        <section>
          <div class="container"><div class="row">{cols}</div></div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    assert sections[0]["type"] == "cards"
    content = sections[0]["content"]
    assert content["headings"] == ["Benefit 1", "Benefit 2", "Benefit 3"]
    assert content["paragraphs"] == [f"Why benefit {n} matters." for n in range(1, 4)]


def test_headingless_image_strip_does_not_classify_as_cards():
    """Badge/logo rows (images only, no headings) must not become galleries."""
    badges = "".join(
        f'<div class="col col-sm-4"><img src="/badge{n}.png" alt=""></div>'
        for n in range(1, 4)
    )
    html = _wrap(
        f"""
        <section>
          <div class="wrap"><div class="row">{badges}</div></div>
          <p>Proud members of these organizations.</p>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    assert sections[0]["type"] not in ("cards", "gallery")


def test_article_body_with_repeated_headings_stays_content():
    """Free-flowing article markup (headings not wrapped in sibling cards)."""
    body = "".join(
        f"<h2>Subhead {n}</h2><p>Paragraph for subhead {n}.</p>" for n in range(1, 5)
    )
    html = _wrap(f'<section><div class="article-body">{body}</div></section>')

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    assert sections[0]["type"] == "content"


# ---------------------------------------------------------------------------
# layout bands must split apart (not read as uniform card grids)
# ---------------------------------------------------------------------------


def test_repeated_layout_bands_split_into_sections():
    """DNN layout bands sharing a class are sections, not a card grid."""
    html = _wrap(
        """
        <header class="header_bg"><img src="/logo.png" alt="logo"></header>
        <section>
          <div class="dnn_layout clearfix"><div class="row"><div class="col-sm-12">
            <h2>Websites from Concept to Creation</h2>
            <p>The foundation for your business is a well-designed site with plenty of explanatory text to carry weight.</p>
          </div></div></div>
          <div class="Full_Screen_PaneE"><div class="DnnModule"><div class="White">
            <h2>Each Website Includes</h2>
            <ul><li>Hosting</li><li>Design</li><li>SEO</li></ul>
          </div></div></div>
          <div class="dnn_layout clearfix"><div class="row"><div class="col-sm-12">
            <h2>Our Prices</h2>
            <p>Website Only and Branding Package plans with long descriptive copy for each plan offered here.</p>
          </div></div></div>
        </section>
        <footer class="footer_box"><p>Copyright</p></footer>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 3
    first_headings = [s["content"]["headings"][0] for s in sections]
    assert first_headings == [
        "Websites from Concept to Creation",
        "Each Website Includes",
        "Our Prices",
    ]


def test_uniform_card_grid_still_not_split():
    """A real card grid (uniform col children) stays one section."""
    cards = "".join(
        f'<div class="col-md-4 feature"><h3>Card {n}</h3><p>Text {n}.</p></div>'
        for n in range(1, 4)
    )
    html = _wrap(f'<section><div class="cards">{cards}</div></section>')

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    assert len(sections[0]["content"]["headings"]) == 3


# ---------------------------------------------------------------------------
# hidden-content stripping (rendered crawl visibility + aria-hidden)
# ---------------------------------------------------------------------------


def test_hidden_unique_content_is_kept():
    """Hidden subtrees with text the visible page never shows are withheld
    content behind a JS reveal (inactive tabs, carousel slides) — stripping
    them lost a reviews carousel's every slide but the active one."""
    html = _wrap(
        """
        <section>
          <h2>What Clients Say</h2>
          <div class="tab-pane active"><p>Visible testimonial quote.</p></div>
          <div class="tab-pane" data-migrate-hidden="1">
            <p>Hidden testimonial one with a very long body.</p>
            <p>Hidden testimonial two with a very long body.</p>
          </div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    paragraphs = sections[0]["content"]["paragraphs"]
    assert "Visible testimonial quote." in paragraphs
    assert "Hidden testimonial one with a very long body." in paragraphs
    assert "Hidden testimonial two with a very long body." in paragraphs


def test_hidden_duplicate_row_twin_is_dropped():
    """Builder markup renders each row twice (desktop/mobile twins) with one
    hidden — the duplicate must not double every section's content."""
    html = _wrap(
        """
        <section>
          <div class="row"><h2>Residential Plumbing</h2>
            <p>We fix leaks and install fixtures for homes.</p></div>
          <div class="row mobile-variant" data-migrate-hidden="1">
            <h2>Residential Plumbing</h2>
            <p>We fix leaks and install fixtures for homes.</p></div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    assert sections[0]["content"]["headings"] == ["Residential Plumbing"]
    assert sections[0]["content"]["paragraphs"] == [
        "We fix leaks and install fixtures for homes.",
    ]


def test_hidden_popup_chrome_is_dropped_even_when_unique():
    """Hidden UI chrome (popups, cookie banners) has unique text by nature
    but is never page content."""
    html = _wrap(
        """
        <section>
          <h2>Our Services</h2>
          <p>Full-service plumbing for the metro.</p>
          <div class="dmPopup" data-migrate-hidden="1">
            <p>Content, including images, displayed on this website is protected.</p>
          </div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    assert sections[0]["content"]["paragraphs"] == [
        "Full-service plumbing for the metro.",
    ]


def test_aria_hidden_subtrees_are_dropped():
    """aria-hidden carousel clones never extract."""
    html = _wrap(
        """
        <section>
          <h2>Recent Posts</h2>
          <div class="owl-item"><h3>Post One</h3><p>Excerpt one.</p></div>
          <div class="owl-item cloned" aria-hidden="true"><h3>Post One</h3><p>Excerpt one.</p></div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    content = sections[0]["content"]
    assert content["headings"] == ["Recent Posts", "Post One"]
    assert content["paragraphs"] == ["Excerpt one."]


def test_global_element_carries_band_colors():
    """Header/footer extraction picks up rendered-crawl background stamps."""
    html = (
        "<!doctype html><html><body>"
        '<header class="header_bg" data-migrate-bg="rgb(20, 20, 20)" data-migrate-color="rgb(255, 255, 255)">'
        '<img src="/logo.png" alt="Logo"><ul><li><a href="/">Home</a></li></ul>'
        "</header>"
        "<main><section><h1>Body</h1><p>Text</p></section></main>"
        "</body></html>"
    )

    result = extract_global_element(html, BASE_URL, "header")

    assert result is not None
    assert result["content"]["background_color"] == "rgb(20, 20, 20)"
    assert result["content"]["text_color"] == "rgb(255, 255, 255)"


def test_multi_element_text_keeps_separators():
    """Stacked spans/lines inside one element must not concatenate run-on."""
    html = _wrap(
        """
        <section>
          <h2><span>NEED TO TALK TO SOMEONE?</span><span>GIVE US A CALL</span></h2>
          <p><strong>What is the newest update?</strong>Google Chrome flags HTTP pages.</p>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    content = sections[0]["content"]
    assert content["headings"][0] == "NEED TO TALK TO SOMEONE? GIVE US A CALL"
    assert content["paragraphs"][0] == "What is the newest update? Google Chrome flags HTTP pages."


def test_article_body_with_featured_image_is_not_bio():
    """A full article (1 image + many long paragraphs) must stay content."""
    paragraphs = "".join(
        f"<p>Paragraph {n} of the article body, long enough that the page is "
        f"clearly a written article and not a short about-us blurb at all.</p>"
        for n in range(1, 9)
    )
    html = _wrap(
        f"""
        <section>
          <h1>It's Time to Get Serious About Security</h1>
          <img src="/security-promo.jpg" alt="Security">
          {paragraphs}
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["type"] == "content"


def test_footer_extraction_captures_social_and_copyright():
    html = (
        "<!doctype html><html><body><main><section><h1>Body</h1><p>Text</p></section></main>"
        '<footer class="footer_box">'
        '<a href="https://www.facebook.com/cmw"><i class="fa-facebook"></i></a>'
        '<a href="https://twitter.com/cmw"><i class="fa-twitter"></i></a>'
        '<span class="footer">Copyright 2026 by Clicks &amp; Mortar Websites</span>'
        "</footer></body></html>"
    )

    result = extract_global_element(html, BASE_URL, "footer")

    content = result["content"]
    assert content["social_links"] == [
        {"label": "Facebook", "href": "https://www.facebook.com/cmw"},
        {"label": "Twitter", "href": "https://twitter.com/cmw"},
    ]
    assert content["copyright_text"] == "Copyright 2026 by Clicks & Mortar Websites"


def test_post_body_gains_date_and_tag_meta_line():
    """Blog byline (detail-date + label spans) leads the content paragraphs."""
    paragraphs = "".join(
        f"<p>Paragraph {n} of the security article, long enough to keep this "
        f"section out of the bio classification path entirely.</p>"
        for n in range(1, 8)
    )
    html = _wrap(
        f"""
        <section>
          <div class="detail-date">21 Sep</div>
          <span class="label label-default">Website Security</span>
          <span class="label label-default">Website Updates</span>
          <h1>It's Time to Get Serious About Security</h1>
          {paragraphs}
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["type"] == "content"
    assert sections[0]["content"]["paragraphs"][0] == "21 Sep — Website Security, Website Updates"


def test_sections_without_byline_markup_are_unchanged():
    html = _wrap("<section><h2>About</h2><p>First paragraph.</p><p>Second one.</p><p>Third paragraph here to avoid bio.</p></section>")

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["content"]["paragraphs"][0] == "First paragraph."


def test_bold_only_paragraphs_keep_emphasis_markup():
    """Pseudo-subheadings (<p><strong>) keep <strong> so hierarchy survives."""
    body = (
        "<p><strong>What is the newest update?</strong></p>"
        "<p>Google Chrome now flags HTTP pages as insecure for all users.</p>"
        "<p><strong>What does that mean for you?</strong></p>"
        "<p>Visitors will see a warning, which erodes trust in your brand.</p>"
        "<p>One more paragraph so the section is clearly an article body.</p>"
    )
    html = _wrap(f"<section><h1>Security</h1>{body}</section>")

    sections = extract_sections(html, BASE_URL)

    paragraphs = sections[0]["content"]["paragraphs"]
    assert "<strong>What is the newest update?</strong>" in paragraphs
    assert "<strong>What does that mean for you?</strong>" in paragraphs
    assert "Google Chrome now flags HTTP pages as insecure for all users." in paragraphs


def test_paragraph_with_inline_bold_is_not_wrapped():
    """A paragraph that merely contains a bold word stays plain."""
    html = _wrap(
        "<section><h2>Note</h2>"
        "<p>This is <strong>very</strong> important to remember always.</p>"
        "<p>Second paragraph for body length and to avoid bio classification.</p>"
        "<p>Third paragraph keeps this section out of the bio path entirely.</p>"
        "</section>"
    )

    sections = extract_sections(html, BASE_URL)

    paragraphs = sections[0]["content"]["paragraphs"]
    assert paragraphs[0] == "This is very important to remember always."


def test_plan_heading_absorbs_its_price():
    """Pricing card price spans fold into the plan heading text."""
    html = _wrap(
        """
        <section>
          <div class="price-table">
            <div class="col-md-6 price-card">
              <div class="price_title"><h2>Website Only</h2></div>
              <div class="price_holder"><div class="price_box"><div class="box">
                <span class="currency">$</span><span class="price">99.95</span>
                <span class="period">/month</span></div></div></div>
            </div>
            <div class="col-md-6 price-card">
              <div class="price_title"><h2>Branding Package</h2></div>
              <div class="price_holder"><div class="price_box"><div class="box">
                <span class="currency">$</span><span class="price">249.95</span>
                <span class="period">/month</span></div></div></div>
            </div>
          </div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    headings = sections[0]["content"]["headings"]
    assert "Website Only — $99.95/month" in headings
    assert "Branding Package — $249.95/month" in headings


def test_heading_without_price_is_unchanged():
    html = _wrap("<section><h2>Plain Heading</h2><p>Body text that is reasonably long here.</p><p>Second.</p><p>Third paragraph.</p></section>")

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["content"]["headings"][0] == "Plain Heading"


def test_stacked_modules_in_one_pane_split_into_sections():
    """A feature band stacked above a portfolio grid in one pane = two sections."""
    features = "".join(
        f'<div class="infobox infobox0{n} fadeInLeft delay{n}"><h3>Feature {n}</h3>'
        f"<p>Why feature {n} matters to you.</p></div>"
        for n in range(1, 5)
    )
    portfolio = "".join(
        f'<div class="work-item"><img src="/work/{n}.jpg" alt=""><h4>Project {n}</h4></div>'
        for n in range(1, 5)
    )
    html = _wrap(
        f"""
        <header class="header_bg"><img src="/logo.png" alt="l"></header>
        <div class="Full_Screen_Pane">
          <div class="DnnModule feature-mod"><div class="band">{features}</div></div>
          <div class="DnnModule portfolio-mod"><div class="grid">{portfolio}</div></div>
        </div>
        <footer class="footer_box"><p>c</p></footer>
        """
    )

    sections = extract_sections(html, BASE_URL)

    feature_headings = [
        h for s in sections for h in s["content"]["headings"] if h.startswith("Feature")
    ]
    project_headings = [
        h for s in sections for h in s["content"]["headings"] if h.startswith("Project")
    ]
    assert feature_headings == ["Feature 1", "Feature 2", "Feature 3", "Feature 4"]
    assert len(project_headings) == 4
    # the two groups must land in different sections, not one swallowing the other
    feature_section = next(s for s in sections if "Feature 1" in s["content"]["headings"])
    assert "Project 1" not in feature_section["content"]["headings"]


def test_animated_card_grid_groups_despite_varying_classes():
    """Per-card animation/index class variation still groups as one card row."""
    cards = "".join(
        f'<div class="infobox infobox0{n} animation_item fadeInRight delay{n}">'
        f"<h3>Benefit {n}</h3><p>Detail {n}.</p></div>"
        for n in range(1, 4)
    )
    html = _wrap(f'<section><div class="row">{cards}</div></section>')

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["type"] == "cards"
    assert sections[0]["content"]["headings"] == ["Benefit 1", "Benefit 2", "Benefit 3"]


def test_post_grid_cards_get_excerpts_not_full_bodies():
    """Recent-posts/gallery cards truncate long bodies to an excerpt."""
    long_body = " ".join(f"sentence number {n} in the article body" for n in range(1, 40))
    cards = "".join(
        f'<div class="post-card"><img src="/p{n}.jpg" alt=""><h3>Post {n}</h3>'
        f"<p>{long_body}</p></div>"
        for n in range(1, 4)
    )
    html = _wrap(f'<section><div class="posts">{cards}</div></section>')

    sections = extract_sections(html, BASE_URL)

    for paragraph in sections[0]["content"]["paragraphs"]:
        assert len(paragraph) <= 245
        assert paragraph.endswith("…")


def test_feature_cards_keep_full_text():
    """Non-post feature cards (no images) are not excerpt-truncated."""
    body = "This benefit description is moderately long but should never be cut because feature cards are not post grids and their copy is the whole point of the card here."
    cards = "".join(
        f'<div class="col-sm-4 feat"><h3>Benefit {n}</h3><p>{body}</p></div>'
        for n in range(1, 4)
    )
    html = _wrap(f'<section><div class="row">{cards}</div></section>')

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["type"] == "cards"
    assert sections[0]["content"]["paragraphs"][0] == body


def test_heading_inside_blockquote_is_not_a_section_heading():
    """A pull-quote's <h3> inside a <blockquote> must not become a heading.

    Uses a gallery section (images present) — a lone quote with no gallery is
    a testimonial and takes a different path.
    """
    html = _wrap(
        """
        <section>
          <h2>Lighting</h2>
          <p>Landscape lighting changes how people see your property at night here.</p>
          <blockquote class="dg-blockquote">
            <h3>I believe a leaf of grass is no less than the journey-work of the stars</h3>
            <footer><cite>Walt Whitman</cite></footer>
          </blockquote>
          <a href="/1.jpg"><img src="/t1.jpg" alt="one"></a>
          <a href="/2.jpg"><img src="/t2.jpg" alt="two"></a>
          <a href="/3.jpg"><img src="/t3.jpg" alt="three"></a>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["type"] == "gallery"
    headings = sections[0]["content"]["headings"]
    assert "Lighting" in headings
    assert not any("leaf of grass" in h for h in headings)


def test_testimonial_maps_quotes_and_names_to_card_slots():
    """Blockquote quotes -> text slots, avatar alts -> name headings."""
    html = _wrap(
        """
        <section class="testimonials">
          <h2>What Clients Say</h2>
          <div class="t"><img src="/a1.jpg" alt="Carlos S."><blockquote><p>They were great to work with.</p></blockquote></div>
          <div class="t"><img src="/a2.jpg" alt="Bernard W."><blockquote><p>Highly recommended team.</p></blockquote></div>
          <div class="t"><img src="/a3.jpg" alt="Dr. Myra F."><blockquote><p>A genuine pleasure throughout.</p></blockquote></div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["type"] == "testimonial"
    content = sections[0]["content"]
    assert content["paragraphs"] == [
        "They were great to work with.",
        "Highly recommended team.",
        "A genuine pleasure throughout.",
    ]
    assert content["headings"] == ["Carlos S.", "Bernard W.", "Dr. Myra F."]
    # raw avatar images are dropped (template has no image slot)
    assert content["images"] == []


def test_two_plan_pricing_splits_into_per_plan_sections():
    """Each pricing plan becomes its own section so both plans + lists render."""
    html = _wrap(
        """
        <section>
          <div class="row">
            <div class="col-md-6 plan">
              <h3>Website Only</h3>
              <div class="price_holder"><span>$</span><span class="price">99.95</span><span>/month</span></div>
              <ul><li>Unlimited Pages</li><li>Hosting</li><li>SEO Friendly</li></ul>
            </div>
            <div class="col-md-6 plan">
              <h3>Branding Package</h3>
              <div class="price_holder"><span>$</span><span class="price">249.95</span><span>/month</span></div>
              <ul><li>Everything in Website Only</li><li>Logo Design</li><li>Business Cards</li></ul>
            </div>
          </div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    headings = [s["content"]["headings"][0] for s in sections if s["content"].get("headings")]
    assert "Website Only — $99.95/month" in headings
    assert "Branding Package — $249.95/month" in headings
    plan1 = next(s for s in sections if s["content"]["headings"][:1] == ["Website Only — $99.95/month"])
    plan2 = next(s for s in sections if s["content"]["headings"][:1] == ["Branding Package — $249.95/month"])
    assert "Hosting" in plan1["content"]["list_items"]
    assert "Logo Design" in plan2["content"]["list_items"]
    assert "Logo Design" not in plan1["content"]["list_items"]


def test_single_priced_block_does_not_split():
    """One plan (or a non-pricing list) stays a single section."""
    html = _wrap(
        """
        <section>
          <div class="col-md-6"><h3>Only Plan</h3>
            <div class="price"><span>$</span><span class="price">10</span></div>
            <ul><li>Feature A</li><li>Feature B</li></ul>
          </div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    priced = [s for s in sections if s["content"].get("headings") and "Only Plan" in s["content"]["headings"][0]]
    assert len(priced) == 1


def test_blog_listing_with_article_excerpts_classifies_as_blog_cards():
    """Anchor-thumbnail post cards with excerpts route to blog_cards, not gallery."""
    posts = "".join(
        f'<article class="list-post"><a href="/p{n}"><img src="/t{n}.jpg" alt=""></a>'
        f"<h2>Post {n} Title</h2>"
        f"<p>An excerpt for post {n} that is clearly long enough to read as a teaser.</p>"
        f'<a href="/p{n}">CMW Team</a></article>'
        for n in range(1, 5)
    )
    html = _wrap(f'<section><div class="blog-timeline">{posts}</div></section>')

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["type"] == "blog_cards"
    content = sections[0]["content"]
    assert len(content["headings"]) == 4
    assert any("excerpt for post 1" in p for p in content["paragraphs"])


def test_anchor_image_gallery_without_excerpts_stays_gallery():
    """Plain anchor-wrapped thumbnails (no excerpts/articles) are still galleries."""
    imgs = "".join(
        f'<a href="/full{n}.jpg"><img src="/t{n}.jpg" alt="Shot {n}"></a>'
        for n in range(1, 5)
    )
    html = _wrap(f"<section><h2>Portfolio</h2>{imgs}</section>")

    sections = extract_sections(html, BASE_URL)
    assert sections[0]["type"] == "gallery"


# -- Alternating two-column (Split Media) sections --


def _split_row(text_col: str, image_col: str, swap: bool = False) -> str:
    """Build a Bootstrap two-column row of a text column and an image column.

    When ``swap`` is set the columns carry push/pull classes (the source
    encodes an image-on-the-left row by visually swapping DOM order), mirroring
    edca's ``col-sm-push-6`` / ``col-sm-pull-6`` markup.
    """
    text_classes = "col col-sm-6 col-sm-push-6" if swap else "col col-sm-6"
    image_classes = "col col-sm-6 col-sm-pull-6" if swap else "col col-sm-6"
    return (
        '<div class="row">'
        f'<div class="{text_classes}">{text_col}</div>'
        f'<div class="{image_classes}">{image_col}</div>'
        "</div>"
    )


def test_alternating_two_column_rows_split_into_one_section_each():
    """A section of alternating image+text rows becomes one Split Media section per row."""
    rows = (
        _split_row("<h3>Patented Technology</h3><p>Controlled gasification.</p>",
                   '<img src="/wte-1.jpg">', swap=True)
        + _split_row("<h3>Large Scale Plants</h3><p>Up to 2000 tons per day.</p>",
                     '<img src="/wte-2.jpg">', swap=False)
        + _split_row("<h3>Mitigate Emissions</h3><p>Scrubbers neutralize acid gases.</p>",
                     '<img src="/wte-3.jpg">', swap=True)
    )
    html = _wrap(f"<section>{rows}</section>")

    sections = extract_sections(html, BASE_URL)

    assert [s["type"] for s in sections] == ["split", "split", "split"]
    assert sections[0]["content"]["headings"] == ["Patented Technology"]
    assert sections[0]["content"]["images"][0]["src"] == "https://example.com/wte-1.jpg"


def test_split_media_alternates_image_side_via_push_pull():
    """Push/pull rows render image-left; plain rows render image-right."""
    rows = (
        _split_row("<h3>Left image</h3><p>Body one.</p>", '<img src="/a.jpg">', swap=True)
        + _split_row("<h3>Right image</h3><p>Body two.</p>", '<img src="/b.jpg">', swap=False)
    )
    html = _wrap(f"<section>{rows}</section>")

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["template"] == "Split Media"
    assert sections[1]["template"] == "Split Media Reverse"


def test_split_media_carries_all_paragraphs_per_row():
    """Every paragraph in a row's text column survives onto its section."""
    rows = (
        _split_row("<h3>One</h3><p>First.</p><p>Second.</p><p>Third.</p>",
                   '<img src="/a.jpg">', swap=False)
        + _split_row("<h3>Two</h3><p>Alpha.</p>", '<img src="/b.jpg">', swap=True)
    )
    html = _wrap(f"<section>{rows}</section>")

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["content"]["paragraphs"] == ["First.", "Second.", "Third."]


def test_single_split_row_is_not_treated_as_split_media():
    """A lone image+text row stays on the Bio path, not the multi-row splitter."""
    html = _wrap(
        "<section>"
        + _split_row("<h3>About</h3><p>One paragraph.</p><p>Another.</p>",
                     '<img src="/solo.jpg">', swap=False)
        + "</section>"
    )

    sections = extract_sections(html, BASE_URL)

    assert all(s["type"] != "split" for s in sections)


def test_split_media_inherits_section_background():
    """Split rows carry the parent section's resolved background/text color."""
    rows = (
        _split_row("<h3>One</h3><p>Body.</p>", '<img src="/a.jpg">', swap=False)
        + _split_row("<h3>Two</h3><p>Body.</p>", '<img src="/b.jpg">', swap=True)
    )
    html = _wrap(f'<section style="background-color: #f4f4f4">{rows}</section>')
    css = "section { color: rgb(102, 102, 102); }"

    sections = extract_sections(html, BASE_URL, css_text=css)

    assert sections[0]["content"]["background_color"] == "#f4f4f4"


# -- Nested-section container descent (modern CMS / Vanjaro-built sources) --


def test_descends_into_outer_section_wrapping_distinct_sections():
    """A page nested in one outer <section> surfaces its real child sections."""
    html = _wrap(
        """
        <section class="vj-section">
          <section class="vj-section hero">
            <h1>A Full Service Company</h1>
            <p>Call us any time.</p>
          </section>
          <section class="vj-section grid">
            <h2>Why Choose Us</h2>
            <p>Trusted for decades.</p>
          </section>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 2
    assert sections[0]["content"]["headings"] == ["A Full Service Company"]
    assert sections[1]["content"]["headings"] == ["Why Choose Us"]


def test_outer_section_with_uniform_card_grid_stays_whole():
    """An outer <section> whose children are a uniform card grid is not split."""
    cards = "".join(
        f'<article class="card"><h3>Service {n}</h3><img src="/s{n}.jpg">'
        f"<p>Description {n}.</p></article>"
        for n in range(1, 4)
    )
    html = _wrap(f'<section class="vj-section">{cards}</section>')

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    assert sections[0]["type"] == "cards"


def test_extract_content_includes_h5_and_h6_headings():
    """Small feature labels marked up as h5/h6 are captured, not dropped."""
    html = _wrap(
        """
        <section>
          <h5>Nation Wide Bonding</h5>
          <h5>We Accept Collateral</h5>
          <h6>Available 24/7</h6>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)
    headings = sections[0]["content"]["headings"]

    assert "Nation Wide Bonding" in headings
    assert "We Accept Collateral" in headings
    assert "Available 24/7" in headings


def test_chrome_named_page_wrapper_descends_to_content_sections():
    """A chrome-named wrapper holding the whole page body (Duda stamps
    standardHeaderLayout/dmFreeHeader on it) must descend into real sections
    instead of being discarded as chrome, which lost 100% of every page."""
    html = """<!doctype html><html><body>
      <div class="standardHeaderLayout dmFreeHeader">
        <div><div><div><div><div><div><div>
          <div class="dmHeaderContainer"><p>Logo</p></div>
          <div class="dmBody">
            <div>
              <div class="dmRespRow"><h2>Residential Plumbing</h2>
                <p>We fix leaks and install fixtures for homes across the city.</p></div>
              <div class="dmRespRow"><h2>Commercial Plumbing</h2>
                <p>Backflow testing and code compliance for businesses large and small.</p></div>
            </div>
          </div>
          <div class="dmFooterContainer"><nav><a href="/">Home</a></nav>
            <p>Phone: (405) 555-0100</p></div>
        </div></div></div></div></div></div></div>
      </div>
      <div class="dmPopup"><p>x</p></div>
    </body></html>"""

    sections = extract_sections(html, BASE_URL)

    headings = [h for s in sections for h in s["content"].get("headings", [])]
    assert "Residential Plumbing" in headings
    assert "Commercial Plumbing" in headings
    paragraphs = " ".join(p for s in sections for p in s["content"].get("paragraphs", []))
    assert "Phone:" not in paragraphs
    assert "Logo" not in paragraphs


def test_dominant_footer_on_sparse_page_stays_chrome():
    """A footer that dominates a sparse page's text (image-heavy gallery
    pages) is still chrome — dominance alone must not rescue it as content."""
    html = """<!doctype html><html><body>
      <div class="dmHeaderContainer"><p>Logo</p></div>
      <h1>View Our Photos</h1>
      <div class="dmFooterContainer">
        <nav><a href="/">Home</a><a href="/gallery">Gallery</a></nav>
        <p>Phone: (405) 555-0100 | Serving: Oklahoma City, OK | Hours: 24-Hour Emergency</p>
        <p>Family owned and operated for over four decades serving the metro area.</p>
      </div>
    </body></html>"""

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    assert sections[0]["content"]["headings"] == ["View Our Photos"]


def test_bare_heading_element_extracts_its_own_text():
    """An element that IS a heading (promoted to top level by wrapper
    descent) extracts its own text — find_all alone excludes self."""
    html = _wrap("<h1>Standalone Heading</h1>")

    sections = extract_sections(html, BASE_URL)

    assert len(sections) == 1
    assert sections[0]["content"]["headings"] == ["Standalone Heading"]


def test_extract_global_element_falls_back_to_class_named_chrome():
    """Builder markup (Duda) has no <header>/<footer> tags — globals come
    from class-named containers, skipping the chrome-named page wrapper."""
    html = """<!doctype html><html><body>
      <div class="standardHeaderLayout dmFreeHeader">
        <div class="dmHeaderContainer"><nav><ul>
          <li><a href="/">Home</a></li><li><a href="/gallery">Gallery</a></li>
        </ul></nav></div>
        <div class="dmBody">
          <h1>Welcome</h1>
          <p>Plenty of body copy so the page wrapper dominates the text share
          and the header container clearly does not. More copy to be safe.</p>
        </div>
        <div class="dmFooterContainer"><p>Copyright 2026 Ace's Three</p></div>
      </div>
    </body></html>"""

    header = extract_global_element(html, BASE_URL, "header")
    footer = extract_global_element(html, BASE_URL, "footer")

    assert header is not None
    assert header["type"] == "header"
    labels = [item["label"] for item in header["content"]["nav_items"]]
    assert "Home" in labels and "Gallery" in labels
    assert footer is not None
    assert "Copyright 2026 Ace's Three" in footer["content"]["paragraphs"]


def test_lazy_loaded_images_extract_from_data_src():
    """Lazy-loading galleries carry the URL in data-src (Duda omits src
    entirely) — those images must not migrate as blank boxes."""
    html = _wrap(
        """
        <section class="gallery">
          <h2>Bathroom Plumbing</h2>
          <img data-src="/photos/bathroom.jpg" alt="Bathroom">
          <img src="data:image/gif;base64,R0lGOD" data-src="/photos/kitchen.jpg" alt="Kitchen">
          <img src="/photos/eager.jpg" alt="Eager">
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    srcs = [image["src"] for image in sections[0]["content"]["images"]]
    assert f"{BASE_URL}photos/bathroom.jpg" in srcs
    assert f"{BASE_URL}photos/kitchen.jpg" in srcs
    assert f"{BASE_URL}photos/eager.jpg" in srcs


def test_camelcase_button_classes_extract_as_buttons():
    """Builder CTAs (Duda's dmButtonLink/dmOnlyButton) are buttons, not plain
    links — the case-sensitive class test filed them under links, which
    nothing downstream renders."""
    html = _wrap(
        """
        <section>
          <h2>Residential Plumbing Solutions</h2>
          <p>Your home's plumbing deserves expert care.</p>
          <a class="dmButtonLink dmOnlyButton" href="/plumbing-estimate">Request a Quote</a>
          <p>Call <a href="/contact">our team</a> for details.</p>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    buttons = sections[0]["content"]["buttons"]
    assert buttons == [
        {"text": "Request a Quote", "href": f"{BASE_URL}plumbing-estimate"},
    ]
    link_texts = [link["text"] for link in sections[0]["content"]["links"]]
    assert "our team" in link_texts
    assert "Request a Quote" not in link_texts


def test_form_fields_extract_names_types_labels_required():
    """A real HTML form yields a field inventory; hidden/submit inputs are
    plumbing, not fields."""
    html = _wrap(
        """
        <section class="contact">
          <h2>Get In Touch</h2>
          <form action="/submit-quote" method="post">
            <input type="hidden" name="csrf" value="tok">
            <label for="fname">First Name</label>
            <input type="text" id="fname" name="first_name" required>
            <input type="email" name="email" placeholder="Your email">
            <textarea name="message" aria-label="Message"></textarea>
            <input type="submit" value="Send">
          </form>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    content = sections[0]["content"]
    assert content["form_action"] == f"{BASE_URL}submit-quote"
    fields = content["form_fields"]
    assert [f["name"] for f in fields] == ["first_name", "email", "message"]
    assert fields[0] == {
        "name": "first_name", "type": "text", "label": "First Name",
        "placeholder": "", "required": True,
    }
    assert fields[1]["label"] == "Your email"
    assert fields[2]["type"] == "textarea"
    assert fields[2]["label"] == "Message"


def test_formless_section_has_empty_form_fields():
    html = _wrap("<section><h2>About</h2><p>No form here.</p></section>")

    sections = extract_sections(html, BASE_URL)

    assert sections[0]["content"]["form_fields"] == []
    assert sections[0]["content"]["form_action"] == ""


def test_hidden_near_duplicate_with_placeholder_chrome_is_dropped():
    """A hidden editor copy of a carousel wraps the same reviews in
    placeholder chrome ('Slide title'/'Button') — a few novel tokens must
    not make the whole duplicate read as unique content."""
    html = _wrap(
        """
        <section>
          <h2>What Our Customers Say</h2>
          <div class="slide"><p>Ace's three are the best plumbing company in the metro area today. - Suzanna S.</p></div>
          <div class="slider-editor-copy" data-migrate-hidden="1">
            <h3>Slide title</h3>
            <p>Ace's three are the best plumbing company in the metro area today. - Suzanna S.</p>
            <p>Button</p>
          </div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    paragraphs = " ".join(sections[0]["content"]["paragraphs"])
    assert paragraphs.count("Ace's three are the best") == 1
    assert "Slide title" not in " ".join(sections[0]["content"].get("headings", []))
    assert "Button" not in paragraphs


def test_kept_hidden_slide_still_drops_its_nested_placeholder():
    """Keeping a unique hidden carousel slide must not unhide the slide's
    own hidden 'Slide title' placeholder heading — and a second hidden copy
    of already-kept content is a duplicate."""
    html = _wrap(
        """
        <section>
          <h2>What Our Customers Say</h2>
          <div class="slide"><p>Great service and fair prices every time. - Corinne V.</p></div>
          <div class="slide" data-migrate-hidden="1">
            <h3 class="slide-title" data-migrate-hidden="1">Slide title</h3>
            <p>They rebuilt our water heater the same afternoon we called. - Crystal S.</p>
          </div>
          <div class="slide-copy" data-migrate-hidden="1">
            <p>They rebuilt our water heater the same afternoon we called. - Crystal S.</p>
          </div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    content = sections[0]["content"]
    paragraphs = " ".join(content["paragraphs"])
    assert paragraphs.count("Crystal S.") == 1
    assert "Slide title" not in " ".join(content.get("headings", []))


def test_hidden_placeholder_only_slide_is_dropped_despite_unique_text():
    """A never-configured slider slide is pure editor placeholder text —
    unique on the page, but not content."""
    html = _wrap(
        """
        <section>
          <h2>Our Legacy</h2>
          <p>Serving Oklahoma City for over four decades with licensed plumbers.</p>
          <div class="slide-inner" data-migrate-hidden="1">
            <h3 class="slide-title">Slide title</h3>
            <p>Write your caption here</p>
            <p>Button</p>
          </div>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    content = sections[0]["content"]
    joined = " ".join(content["paragraphs"] + content.get("headings", []) + content.get("list_items", []))
    assert "Slide title" not in joined
    assert "Write your caption" not in joined


def test_list_items_duplicating_paragraphs_are_dropped():
    """Slides render as <li> wrapping <p> — the merged list item must not
    double-render content the paragraphs already carry."""
    html = _wrap(
        """
        <section>
          <h2>What Our Customers Say</h2>
          <ul class="slides">
            <li>
              <p>Great service and fair prices every time we call them out.</p>
              <p>- Corinne V.</p>
            </li>
          </ul>
          <ul class="feature-list">
            <li>Hosting for your website</li>
            <li>Mobile-friendly design</li>
          </ul>
        </section>
        """
    )

    sections = extract_sections(html, BASE_URL)

    content = sections[0]["content"]
    assert "Great service and fair prices every time we call them out." in content["paragraphs"]
    joined_items = " ".join(content["list_items"])
    assert "Great service" not in joined_items
    assert "Hosting for your website" in content["list_items"]
    assert "Mobile-friendly design" in content["list_items"]


_PANE_PAGE = (
    "<html><body>"
    "<header class='site-header'><nav><a href='/'>Home</a><a href='/x'>Work</a></nav></header>"
    "<section id='dnn_content'>"
    "<div class='dnn_layout'><div id='dnn_TopPane' class='Pane'>"
    "<p>Contact us about your next project today.</p></div></div>"
    "<div id='dnn_SidePane' class='Pane'>"
    "<address>PO Box 773</address><a class='btn' href='tel:+12486906559'>Call now</a></div>"
    "</section>"
    "<footer class='site-footer'><p>Copyright 2026.</p></footer>"
    "</body></html>"
)


def test_a_pane_without_a_heading_is_still_a_section() -> None:
    """A DNN pane holding a paragraph, a postal address and a telephone button
    carries no `<h#>` at all. Requiring a heading kept a whole contact block
    inside a wrapper that was then narrowed to a different pane."""

    sections = extract_sections(_PANE_PAGE, BASE_URL)

    texts = [" ".join(str(v) for values in s["content"].values()
                      if isinstance(values, list) for v in values) for s in sections]
    assert any("Contact us about your next project" in text for text in texts)
    assert any("PO Box 773" in text or "Call now" in text for text in texts)
    assert len(sections) >= 2


def test_a_card_grid_is_not_split_into_its_cards() -> None:
    """The heading rule protected leaf sections from being shredded; the pane
    rule must not undo that."""

    grid = (
        "<html><body>"
        "<header class='site-header'><nav><a href='/'>Home</a><a href='/x'>Work</a></nav></header>"
        "<section id='dnn_content'><div id='dnn_ContentPane' class='Pane'>"
        "<div class='card'><h3>Design</h3><p>We design things.</p></div>"
        "<div class='card'><h3>Build</h3><p>We build things.</p></div>"
        "<div class='card'><h3>Host</h3><p>We host things.</p></div>"
        "</div></section>"
        "<footer class='site-footer'><p>Copyright 2026.</p></footer>"
        "</body></html>"
    )

    sections = extract_sections(grid, BASE_URL)

    headings = [h for s in sections for h in s["content"].get("headings", [])]
    assert {"Design", "Build", "Host"} <= set(headings)
    assert len([s for s in sections if s["content"].get("headings")]) == 1


def test_a_builder_pane_is_recognised_exactly_as_the_browser_selects_it() -> None:
    """The rendered script runs `[id^='dnn_'][class*='Pane']`, and a CSS
    attribute match is case-sensitive. A looser Python reading selects panes the
    browser does not, and the two sides then pair against different boundaries —
    which cost oasis-lighting six elements and oasis-probe four."""

    from bs4 import BeautifulSoup

    soup = BeautifulSoup(
        "<div id='dnn_TopPane' class='Pane'>a</div>"
        "<div id='dnn_Wide' class='DnnModule ContentPane'>b</div>"
        "<div id='dnn_Lower' class='pane'>c</div>"
        "<div id='dnn_content'>d</div>"
        "<div id='other_Pane' class='Pane'>e</div>",
        "html.parser",
    )

    assert [tag["id"] for tag in soup.find_all(is_builder_pane)] == ["dnn_TopPane", "dnn_Wide"]
    assert soup.find_all(is_builder_pane) == soup.select("[id^='dnn_'][class*='Pane']")


def test_a_text_block_carrying_inline_markup_is_still_a_paragraph() -> None:
    """Requiring no element children read "has a child" as "is a wrapper", and a
    paragraph routinely carries inline markup: a blog post's date badge is
    `<div class='detail-date'>21 <span class='month'>Sep</span></div>` and it
    reached no element on any page that writes one."""

    from bs4 import BeautifulSoup

    from vanjaro_cli.migration.sections import normalize_text_blocks

    soup = BeautifulSoup(
        "<div class='detail-date'>21 <span class='month'>Sep</span></div>", "html.parser"
    )
    normalize_text_blocks(soup)

    assert [tag.get_text(" ", strip=True) for tag in soup.find_all("p")] == ["21 Sep"]


def test_a_block_nested_inside_a_link_still_makes_its_wrapper_a_wrapper() -> None:
    """Card markup routinely puts a block inside a link. Checking only the direct
    children reads the outer div as phrasing-only, and the same text ends up in a
    paragraph nested inside another paragraph."""

    from bs4 import BeautifulSoup

    from vanjaro_cli.migration.sections import normalize_text_blocks

    soup = BeautifulSoup(
        "<div class='outer'><a href='/x'><div class='inner'>Deep text</div></a></div>",
        "html.parser",
    )
    normalize_text_blocks(soup)

    assert [tag.name for tag in soup.find_all(True)] == ["div", "a", "p"]


def test_a_wrapper_around_blocks_is_not_turned_into_a_paragraph() -> None:
    """The guard still has to hold: a div wrapping other blocks is layout, and
    rewriting it would make one paragraph out of a whole column."""

    from bs4 import BeautifulSoup

    from vanjaro_cli.migration.sections import normalize_text_blocks

    soup = BeautifulSoup(
        "<div class='column'><div class='a'>First block</div>"
        "<div class='b'>Second block</div></div>",
        "html.parser",
    )
    normalize_text_blocks(soup)

    assert soup.find("div", class_="column") is not None
    assert [tag.get_text() for tag in soup.find_all("p")] == ["First block", "Second block"]


def test_a_postal_address_is_extracted_as_a_paragraph() -> None:
    """A section the boundary rules leave unclaimed keeps the raw extractor's
    content rather than a rebuild from its subtree, so the address has to be
    read here too — `<address>` was the one block of prose nothing looked at."""

    sections = extract_sections(
        "<html><body>"
        "<header class='site-header'><nav><a href='/'>Home</a><a href='/x'>Work</a></nav></header>"
        "<section id='dnn_content'><div id='dnn_TopPane' class='Pane'>"
        "<h2>Give us a call</h2>"
        "<address><strong>Clicks and Mortar</strong><br>PO Box 773</address>"
        "</div></section>"
        "<footer class='site-footer'><p>Copyright 2026.</p></footer>"
        "</body></html>",
        BASE_URL,
    )

    paragraphs = [p for section in sections for p in section["content"].get("paragraphs", [])]
    assert "Clicks and Mortar PO Box 773" in paragraphs


def test_a_section_that_is_itself_an_address_extracts_its_own_text() -> None:
    """`_find_all_with_self` exists because wrapper descent can promote a bare
    block to a section; it now takes a list of names, and the element-itself
    case must still work for each of them."""

    from bs4 import BeautifulSoup

    from vanjaro_cli.migration.sections import _extract_content

    element = BeautifulSoup("<address>PO Box 773</address>", "html.parser").find("address")

    assert _extract_content(element, BASE_URL)["paragraphs"] == ["PO Box 773"]


def test_image_links_with_only_a_caption_stay_a_gallery() -> None:
    html = _wrap(
        """
        <section>
          <a href="/1"><img src="/1.jpg" alt="One"><h3>One</h3></a>
          <a href="/2"><img src="/2.jpg" alt="Two"><h3>Two</h3></a>
          <a href="/3"><img src="/3.jpg" alt="Three"><h3>Three</h3></a>
        </section>
        """
    )

    assert extract_sections(html, BASE_URL)[0]["type"] == "gallery"


def test_image_links_that_wrap_their_own_copy_are_cards_with_one_card_per_link() -> None:
    html = _wrap(
        """
        <section>
          <a href="/a"><img src="/a.jpg" alt=""><p>Heating</p><p>Warm homes all winter.</p></a>
          <a href="/b"><img src="/b.jpg" alt=""><p>Cooling</p><p>Cool homes all summer.</p></a>
          <a href="/c"><img src="/c.jpg" alt=""><p>Plumbing</p><p>Leaks fixed fast.</p></a>
        </section>
        """
    )

    section = extract_sections(html, BASE_URL)[0]

    assert section["type"] == "cards"
    content = section["content"]
    assert content["headings"] == ["Heating", "Cooling", "Plumbing"]
    assert content["paragraphs"] == [
        "Warm homes all winter.",
        "Cool homes all summer.",
        "Leaks fixed fast.",
    ]
    assert [link["href"] for link in content["links"]] == [
        "https://example.com/a",
        "https://example.com/b",
        "https://example.com/c",
    ]


def test_a_linked_card_with_one_line_of_text_uses_it_as_the_title() -> None:
    html = _wrap(
        """
        <section><h2>Get in touch</h2><p>We are here to help.</p></section>
        <section>
          <a href="/call"><img src="/p.svg" alt="Phone icon"><div>Call Now</div></a>
          <a href="/book"><img src="/c.svg" alt="Calendar icon"><div>Book Online</div></a>
          <a href="/chat"><img src="/m.svg" alt="Chat icon"><div>Contact Us</div></a>
        </section>
        """
    )

    section = extract_sections(html, BASE_URL)[1]

    assert section["type"] == "cards"
    assert section["content"]["headings"] == ["Call Now", "Book Online", "Contact Us"]


def test_a_badge_strip_under_call_to_action_buttons_is_not_a_gallery() -> None:
    html = _wrap(
        """
        <section>
          <h1>Trusted Local Service</h1>
          <p>Call today.</p>
          <a class="btn" href="/book">Schedule Service</a>
          <a href="https://g.example/r"><img src="/g.svg" alt="Google"></a>
          <a href="https://f.example/r"><img src="/f.svg" alt="Facebook"></a>
          <a href="https://b.example/r"><img src="/b.svg" alt="BBB"></a>
        </section>
        """
    )

    assert extract_sections(html, BASE_URL)[0]["type"] == "hero"


def test_icon_cards_with_a_heading_and_text_each_are_not_a_gallery() -> None:
    html = _wrap(
        """
        <section>
          <div class="grid">
            <div class="cell"><a href="/x"><img src="/1.svg" alt=""></a><h3>Responsive</h3><p>We answer every call.</p></div>
            <div class="cell"><a href="/x"><img src="/2.svg" alt=""></a><h3>Honest</h3><p>We recommend only what you need.</p></div>
            <div class="cell"><a href="/x"><img src="/3.svg" alt=""></a><h3>Local</h3><p>Family owned for years.</p></div>
          </div>
        </section>
        """
    )

    section = extract_sections(html, BASE_URL)[0]

    assert section["type"] == "cards"
    assert section["content"]["headings"] == ["Responsive", "Honest", "Local"]
