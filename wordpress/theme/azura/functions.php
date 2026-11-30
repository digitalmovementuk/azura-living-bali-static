<?php
/**
 * Azura theme v1.0.0
 * The pages are core blocks (group, paragraph, heading, image) plus the azura/embed block
 * from the azura-addon plugin. Each block carries the original element in the "azEl"
 * attribute; inc/render.php prints it back exactly, so the page matches the static site.
 */
defined( 'ABSPATH' ) || exit;
require __DIR__ . '/inc/render.php';

/** Shell parts for the current page (falls back to the home shell). */
function az_shell() {
	$slug = '';
	if ( is_front_page() ) {
		$slug = 'home';
	} elseif ( is_page() ) {
		$slug = get_post_field( 'post_name', get_queried_object_id() );
	}
	$base = get_template_directory() . '/pages/';
	if ( ! $slug || ! is_dir( $base . $slug ) ) {
		$slug = 'home';
	}
	$dir  = $base . $slug . '/';
	$meta = json_decode( (string) @file_get_contents( $dir . 'page.json' ), true ) ?: array();
	return array(
		'html' => $meta['html'] ?? 'lang="en-GB"',
		'body' => $meta['body'] ?? '',
		'head' => (string) @file_get_contents( $dir . 'head.html' ),
		'foot' => (string) @file_get_contents( $dir . 'foot.html' ),
	);
}

/** Front end: print only the original page code plus WordPress's robots tag (noindex on staging). */
add_action( 'template_redirect', function () {
	remove_all_actions( 'wp_head' );
	remove_all_actions( 'wp_footer' );
	remove_all_actions( 'wp_body_open' );
	add_action( 'wp_head', 'wp_robots', 1 );
	foreach ( array( 'wptexturize', 'convert_smilies', 'convert_chars', 'wpautop', 'shortcode_unautop', 'do_shortcode', 'wp_filter_content_tags', 'capital_P_dangit', 'prepend_attachment' ) as $f ) {
		remove_filter( 'the_content', $f );
		remove_filter( 'the_content', $f, 11 );
		remove_filter( 'the_content', $f, 12 );
	}
}, 99 );
add_filter( 'show_admin_bar', '__return_false' );
add_filter( 'wp_robots', function ( $r ) {
	if ( '0' === (string) get_option( 'blog_public' ) ) {
		$r['noindex'] = true;
		$r['nofollow'] = true;
	}
	return $r;
} );

/** Editor: make the extra attributes known so saving keeps them. */
add_action( 'enqueue_block_editor_assets', function () {
	wp_enqueue_script( 'azura-editor', get_template_directory_uri() . '/assets/js/editor.js', array( 'wp-hooks', 'wp-blocks' ), '1.0.0', false );
} );
add_action( 'after_setup_theme', function () {
	add_theme_support( 'responsive-embeds' );
	remove_theme_support( 'core-block-patterns' );
} );
