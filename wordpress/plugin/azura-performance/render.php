<?php
/** Speed changes applied to the rendered page. WordPress content stays editable. */
defined( 'ABSPATH' ) || exit;

function azura_performance_render( $html, $page, $manifest, $plugin_url ) {
	if ( ! str_contains( $html, '</head>' ) || str_contains( $html, 'name="azura-performance"' ) ) {
		return $html;
	}

	$assets = $plugin_url . 'assets/';
	$tags   = new WP_HTML_Tag_Processor( $html );
	$early_form_loaded_directly = false;
	while ( $tags->next_tag() ) {
		switch ( $tags->get_tag() ) {
			case 'IFRAME':
				$form_id = $tags->get_attribute( 'data-form-id' );
				if ( 'early-bird' === $page && 'oGHcVKQ7GsTdjb55Q2yf' === $form_id ) {
					$address = $tags->get_attribute( 'data-lazy-src' );
					if ( is_string( $address ) && str_starts_with( $address, 'https://api.leadconnectorhq.com/widget/form/' ) ) {
						$tags->set_attribute( 'src', $address );
						$tags->remove_attribute( 'data-lazy-src' );
						$tags->remove_attribute( 'data-rocket-lazyload' );
						$early_form_loaded_directly = true;
					}
					$tags->set_attribute( 'loading', 'eager' );
				}
				if ( 'home' === $page && 'inline-SAdKgPTvK83xJrZczQcN-hero' === $tags->get_attribute( 'id' ) ) {
					$tags->set_attribute( 'loading', 'eager' );
				}
				break;
			case 'VIDEO':
				if ( null !== $tags->get_attribute( 'data-azura-hero-video' ) ) {
					$tags->remove_attribute( 'data-src' );
					$tags->remove_attribute( 'poster' );
					$tags->set_attribute( 'preload', 'none' );
					$tags->set_attribute( 'data-azura-video-desktop', $assets . $manifest['videos']['desktop'] );
					$tags->set_attribute( 'data-azura-video-phone', $assets . $manifest['videos']['phone'] );
				}
				if ( null !== $tags->get_attribute( 'data-azura-founder-video' ) ) {
					$tags->set_attribute( 'preload', 'none' );
				}
				break;
			case 'SOURCE':
				if ( '/assets/video/azura-founder-story.mp4' === $tags->get_attribute( 'src' ) ) {
					$tags->set_attribute( 'src', $assets . $manifest['videos']['founder'] );
				}
				break;
			case 'IMG':
				azura_performance_picture( $tags, $assets, $manifest['photos'] );
				break;
		}
	}

	$html = $tags->get_updated_html();
	if ( $early_form_loaded_directly ) {
		// The direct iframe now also works without the parent's lazy-loading script.
		$html = preg_replace(
			'~<noscript>\s*<iframe\b[^>]*\bdata-form-id=["\']oGHcVKQ7GsTdjb55Q2yf["\'][^>]*>\s*</iframe>\s*</noscript>~i',
			'',
			$html
		);
	}
	return azura_performance_head( $html, $page, $manifest, $plugin_url );
}

function azura_performance_picture( $tag, $assets, $photos ) {
	$prefix = $tag->get_attribute( 'data-lazy-src' ) ? 'data-lazy-' : '';
	$source = $tag->get_attribute( $prefix . 'src' );
	if ( ! is_string( $source ) || $tag->get_attribute( $prefix . 'srcset' ) ) {
		return;
	}
	$path = parse_url( $source, PHP_URL_PATH );
	$photo = $photos[ preg_replace( '/\.[^.\/]+$/', '', $path ?? '' ) ] ?? null;
	if ( ! $photo ) {
		return;
	}
	$desktop = $assets . $photo['desktop'];
	$phone   = $assets . $photo['phone'];
	$tag->set_attribute( $prefix . 'src', $desktop );
	$tag->set_attribute( $prefix . 'srcset', $phone . ' 640w, ' . $desktop . ' 1200w' );
	$tag->set_attribute( $prefix . 'sizes', '(max-width: 767px) 100vw, (max-width: 1232px) calc(100vw - 32px), 1200px' );
	$tag->set_attribute( 'decoding', 'async' );
}

function azura_performance_head( $html, $page, $manifest, $plugin_url ) {
	$assets = $plugin_url . 'assets/';
	$poster = $manifest['priorities']['home']['source'];
	// The guide inherits the homepage preload. It has a text hero.
	$html = preg_replace(
		'~<link\b(?=[^>]*\brel=["\']preload["\'])(?=[^>]*\bhref=["\']' . preg_quote( $poster, '~' ) . '["\'])[^>]*>~i',
		'',
		$html
	);
	$preloads = '<meta name="azura-performance" content="1.0.0">';
	if ( 'home' === $page || 'early-bird' === $page ) {
		$preloads .= '<link rel="preconnect" href="https://api.leadconnectorhq.com">';
	}
	$hero = $manifest['priorities'][ $page ] ?? null;
	if ( ! $hero ) {
		return preg_replace( '~<meta charset[^>]*>~i', '$0' . $preloads, $html, 1 );
	}

	$source = preg_quote( $hero['source'], '~' );
	$background = '';
	if ( 'home' === $page ) {
		$html = preg_replace( '~url\(["\']?' . $source . '["\']?\)~i', 'var(--azura-hero-photo)', $html );
		$preloads .= '<script defer src="' . esc_url( $plugin_url . 'video.js' ) . '"></script>';
	} else {
		// Load the hero without waiting for WP Rocket's lazy background script.
		$selector = '.elementor-3556 .elementor-element.elementor-element-1b229ad';
		$background = $selector . ':not(.elementor-motion-effects-element-type-background),'
			. $selector . ' > .elementor-motion-effects-container > .elementor-motion-effects-layer'
			. '{background-image:var(--azura-hero-photo)!important}';
		$secondary = '/wp-content/uploads/2025/05/A-bird-eye-view-scaled';
		$optimized = $assets . $manifest['photos'][ $secondary ]['desktop'];
		foreach ( array( '.jpeg', '.webp' ) as $extension ) {
			$original = $secondary . $extension;
			$html = str_replace( $original, $optimized, $html );
			$html = str_replace( str_replace( '/', '\\/', $original ), str_replace( '/', '\\/', $optimized ), $html );
		}
	}

	$phone   = esc_url( $assets . $hero['phone'] );
	$desktop = esc_url( $assets . $hero['desktop'] );
	$preloads .= '<link rel="preload" as="image" href="' . $phone . '" media="(max-width:767px)" fetchpriority="high">'
		. '<link rel="preload" as="image" href="' . $desktop . '" media="(min-width:768px)" fetchpriority="high">';
	$css = '<style id="azura-phone-photos">:root{--azura-hero-photo:url("' . $desktop . '")}'
		. '@media(max-width:767px){:root{--azura-hero-photo:url("' . $phone . '")}}'
		. $background . '</style>';
	// Media-qualified links must appear after the viewport tag on mobile.
	if ( preg_match( '~<meta\b[^>]*\bname=["\']viewport["\'][^>]*>~i', $html, $viewport ) ) {
		$html = str_replace( $viewport[0], '', $html );
		$preloads = $viewport[0] . $preloads;
	}
	$html = preg_replace( '~<meta charset[^>]*>~i', '$0' . $preloads, $html, 1 );
	return str_replace( '</head>', $css . '</head>', $html );
}
