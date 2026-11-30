<?php
/**
 * Plugin Name: Azura Performance
 * Description: Responsive photos, earlier enquiry forms and lighter video for Azura's three landing pages.
 * Version: 1.0.0
 * Author: Digital Movement
 */

defined( 'ABSPATH' ) || exit;

require_once __DIR__ . '/render.php';

add_action( 'template_redirect', function () {
	if ( 'azura' !== get_stylesheet() || is_feed() || is_preview() ) {
		return;
	}
	$page = is_front_page() ? 'home' : get_post_field( 'post_name', get_queried_object_id() );
	if ( ! is_page() || ! in_array( $page, array( 'home', 'early-bird', 'bali-property-investment' ), true ) ) {
		return;
	}
	$manifest_file = __DIR__ . '/assets/manifest.json';
	if ( ! is_readable( $manifest_file ) ) {
		return;
	}
	$manifest = json_decode( (string) file_get_contents( $manifest_file ), true );
	if ( empty( $manifest['priorities'] ) || empty( $manifest['photos'] ) || empty( $manifest['videos'] ) ) {
		return;
	}
	$plugin_url = wp_make_link_relative( plugins_url( '', __FILE__ ) ) . '/';
	ob_start( static function ( $html ) use ( $page, $manifest, $plugin_url ) {
		return azura_performance_render( $html, $page, $manifest, $plugin_url );
	} );
} );

function azura_performance_purge_pages() {
	foreach ( array( '/', '/early-bird/', '/bali-property-investment/' ) as $path ) {
		do_action( 'litespeed_purge_url', home_url( $path ) );
	}
}
register_activation_hook( __FILE__, 'azura_performance_purge_pages' );
register_deactivation_hook( __FILE__, 'azura_performance_purge_pages' );
