<?php
// Custom theme functions
// TODO: Add custom post type for portfolio items
// FIXME: Header menu not rendering on mobile devices
// HACK: Using JavaScript to fix menu — should be pure CSS solution
// NOTE: Theme requires WordPress 6.0 or higher

function custom_theme_setup() {
    add_theme_support('title-tag');
    add_theme_support('post-thumbnails');
    // TODO: Add custom image sizes
}
add_action('after_setup_theme', 'custom_theme_setup');
