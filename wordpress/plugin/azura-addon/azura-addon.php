<?php
/**
 * Plugin Name: Azura Add-on
 * Description: "Fixed piece" block for Azura Living Bali: forms, booking calendar, videos, map backgrounds, icons and page code that must stay exactly as built. Shown as a labelled placeholder in the editor.
 * Version: 1.0.0
 * Author: Digital Movement
 */
defined( 'ABSPATH' ) || exit;

add_action( 'init', function () {
	wp_register_script( 'azura-embed-editor', plugins_url( 'editor.js', __FILE__ ), array( 'wp-blocks', 'wp-element' ), '1.0.0', false );
	register_block_type( 'azura/embed', array(
		'api_version'     => 3,
		'title'           => 'Azura fixed piece',
		'category'        => 'embed',
		'editor_script'   => 'azura-embed-editor',
		'attributes'      => array(
			'ref'   => array( 'type' => 'string', 'default' => '' ),
			'label' => array( 'type' => 'string', 'default' => '' ),
		),
		'supports'        => array( 'html' => false, 'reusable' => false ),
		'render_callback' => function ( $a ) {
			$ref = preg_replace( '/[^a-f0-9]/', '', (string) ( $a['ref'] ?? '' ) );
			$f   = __DIR__ . '/fragments/' . $ref . '.html';
			return ( $ref && is_file( $f ) ) ? (string) file_get_contents( $f ) : '';
		},
	) );
} );
