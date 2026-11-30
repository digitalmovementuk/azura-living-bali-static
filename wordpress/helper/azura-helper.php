<?php
/**
 * Azura one-off import helper (must-use plugin). Runs only with ?azura_import=<key> where the key
 * is the content of azura-helper.key next to this file. Deletes itself with &done=1.
 */
defined( 'ABSPATH' ) || exit;

add_action( 'init', function () {
	$kf = __DIR__ . '/azura-helper.key';
	if ( empty( $_GET['azura_import'] ) || ! is_file( $kf ) ) {
		return;
	}
	if ( ! hash_equals( trim( (string) file_get_contents( $kf ) ), (string) $_GET['azura_import'] ) ) {
		return;
	}
	@set_time_limit( 600 );
	nocache_headers();
	$r = array( 'ok' => true, 'steps' => array() );

	if ( ! empty( $_GET['done'] ) ) {
		@unlink( $kf );
		@unlink( __FILE__ );
		wp_send_json( array( 'ok' => true, 'removed' => ! is_file( __FILE__ ) ) );
	}

	$rm = function ( $dir ) use ( &$rm ) {
		if ( ! is_dir( $dir ) ) {
			return;
		}
		foreach ( array_diff( scandir( $dir ), array( '.', '..' ) ) as $f ) {
			$p = $dir . '/' . $f;
			is_dir( $p ) && ! is_link( $p ) ? $rm( $p ) : @unlink( $p );
		}
		@rmdir( $dir );
	};

	$zip = ABSPATH . 'azura-import.zip';
	// The upload service accepts only small files, so the package arrives in numbered pieces.
	$parts = glob( ABSPATH . 'azura-import.zip.part-*' );
	if ( $parts ) {
		sort( $parts, SORT_STRING );
		$out = fopen( $zip, 'wb' );
		foreach ( $parts as $part ) {
			$in = fopen( $part, 'rb' );
			stream_copy_to_stream( $in, $out );
			fclose( $in );
			unlink( $part );
		}
		fclose( $out );
		$r['steps'][] = 'joined ' . count( $parts ) . ' pieces';
		$r['zip_bytes'] = filesize( $zip );
	}
	if ( is_file( $zip ) ) {
		$rm( WP_CONTENT_DIR . '/themes/azura' );
		$rm( WP_CONTENT_DIR . '/plugins/azura-addon' );
		$z = new ZipArchive();
		if ( true !== $z->open( $zip ) ) {
			wp_send_json( array( 'ok' => false, 'error' => 'zip open failed' ) );
		}
		$n = $z->numFiles;
		$ok = $z->extractTo( ABSPATH );
		$z->close();
		$r['steps'][] = array( 'unzip' => $ok, 'files' => $n );
		@unlink( $zip );
	}

	switch_theme( 'azura' );
	$r['steps'][] = array( 'theme' => get_stylesheet() );
	require_once ABSPATH . 'wp-admin/includes/plugin.php';
	$act = activate_plugin( 'azura-addon/azura-addon.php' );
	$r['steps'][] = array( 'addon' => is_wp_error( $act ) ? $act->get_error_message() : 'active' );

	update_option( 'blog_public', '0' );
	update_option( 'permalink_structure', '/%postname%/' );
	update_option( 'blogname', 'Azura Living Bali' );

	$jf = WP_CONTENT_DIR . '/azura-import/pages.json';
	if ( is_file( $jf ) ) {
		$admins = get_users( array( 'role' => 'administrator', 'number' => 1, 'orderby' => 'ID' ) );
		if ( $admins ) {
			wp_set_current_user( $admins[0]->ID );
		}
		kses_remove_filters();
		$pages = json_decode( file_get_contents( $jf ), true );
		$ids   = array();
		foreach ( (array) $pages as $pg ) {
			$ex  = get_page_by_path( $pg['slug'], OBJECT, 'page' );
			$arr = array(
				'post_type'    => 'page',
				'post_status'  => 'publish',
				'post_name'    => $pg['slug'],
				'post_title'   => $pg['title'],
				'post_content' => wp_slash( $pg['content'] ),
				'menu_order'   => (int) ( $pg['order'] ?? 0 ),
			);
			if ( $ex ) {
				$arr['ID'] = $ex->ID;
				$id        = wp_update_post( $arr, true );
			} else {
				$id = wp_insert_post( $arr, true );
			}
			$ids[ $pg['slug'] ] = is_wp_error( $id ) ? $id->get_error_message() : $id;
			if ( ! is_wp_error( $id ) && ! empty( $pg['excerpt'] ) ) {
				update_post_meta( $id, '_azura_description', $pg['excerpt'] );
			}
		}
		$r['steps'][] = array( 'pages' => $ids );
		if ( isset( $ids['home'] ) && is_int( $ids['home'] ) ) {
			update_option( 'show_on_front', 'page' );
			update_option( 'page_on_front', $ids['home'] );
		}
		foreach ( array( 'sample-page' => 'page', 'hello-world' => 'post' ) as $s => $t ) {
			$p = get_page_by_path( $s, OBJECT, $t );
			if ( $p ) {
				wp_trash_post( $p->ID );
			}
		}
		// Media library: register the page images so they show up for editors (no resizing).
		$up = wp_get_upload_dir();
		$n  = 0;
		foreach ( (array) ( json_decode( (string) @file_get_contents( WP_CONTENT_DIR . '/azura-import/media.json' ), true ) ?: array() ) as $rel ) {
			$file = $up['basedir'] . '/' . ltrim( $rel, '/' );
			if ( ! is_file( $file ) ) {
				continue;
			}
			global $wpdb;
			$exists = $wpdb->get_var( $wpdb->prepare( "SELECT post_id FROM $wpdb->postmeta WHERE meta_key='_wp_attached_file' AND meta_value=%s LIMIT 1", ltrim( $rel, '/' ) ) );
			if ( $exists ) {
				continue;
			}
			$ft  = wp_check_filetype( $file );
			$aid = wp_insert_attachment( array(
				'post_mime_type' => $ft['type'] ?: 'image/jpeg',
				'post_title'     => preg_replace( '/\.[^.]+$/', '', basename( $file ) ),
				'post_status'    => 'inherit',
			), $file, 0, true );
			if ( ! is_wp_error( $aid ) ) {
				$n++;
			}
		}
		$r['steps'][] = array( 'media' => $n );
		$rm( WP_CONTENT_DIR . '/azura-import' );
	}
	flush_rewrite_rules( false );
	do_action( 'litespeed_purge_all' );
	$r['blog_public'] = get_option( 'blog_public' );
	$r['front']       = get_option( 'page_on_front' );
	wp_send_json( $r );
}, 1 );
