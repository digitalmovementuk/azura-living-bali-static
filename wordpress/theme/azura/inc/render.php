<?php
/**
 * Render contract (same idea as the Kißelbach build):
 *  azEl = {"t": tag, "a": {attr: value}}  original element of this block.
 *  group      -> <t a>inner blocks</t>
 *  paragraph / heading -> <t a>edited text</t>   (t "" = loose text, printed bare)
 *  image      -> <img a> with src/alt taken from the block (srcset dropped if the image was swapped)
 */
defined( 'ABSPATH' ) || exit;

const AZ_BLOCKS = array( 'core/group', 'core/paragraph', 'core/heading', 'core/image' );
const AZ_VOID   = array( 'img', 'br', 'hr', 'input', 'source', 'wbr', 'meta', 'link', 'area', 'col', 'embed', 'track' );

add_filter( 'register_block_type_args', function ( $args, $name ) {
	if ( in_array( $name, AZ_BLOCKS, true ) ) {
		$args['attributes']         = $args['attributes'] ?? array();
		$args['attributes']['azEl'] = array( 'type' => 'object' );
	}
	return $args;
}, 10, 2 );

function az_attrs( $attrs ) {
	$out = '';
	foreach ( (array) $attrs as $k => $v ) {
		$k = strtolower( (string) $k );
		if ( ! preg_match( '/^[a-z_:][a-z0-9_:.\-]*$/', $k ) ) {
			continue;
		}
		$v = is_array( $v ) ? implode( ' ', $v ) : (string) $v;
		if ( in_array( $k, array( 'href', 'src', 'action', 'formaction', 'xlink:href' ), true ) && preg_match( '/^\s*(javascript|vbscript|data:text)/i', $v ) ) {
			continue;
		}
		$out .= ' ' . $k . '="' . htmlspecialchars( $v, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8', true ) . '"';
	}
	return $out;
}

function az_unwrap( $html ) {
	$html = preg_replace( '/^\s*<[a-zA-Z][a-zA-Z0-9]*\b[^>]*>/', '', $html, 1 );
	return preg_replace( '/<\/[a-zA-Z][a-zA-Z0-9]*>\s*$/', '', $html, 1 );
}

add_filter( 'render_block', function ( $html, $block ) {
	$el = $block['attrs']['azEl'] ?? null;
	if ( ! is_array( $el ) || ! in_array( $block['blockName'], AZ_BLOCKS, true ) ) {
		return $html;
	}
	$tag   = preg_replace( '/[^a-z0-9]/', '', strtolower( (string) ( $el['t'] ?? '' ) ) );
	$attrs = (array) ( $el['a'] ?? array() );
	if ( 'core/image' === $block['blockName'] ) {
		$p = new WP_HTML_Tag_Processor( $html );
		if ( $p->next_tag( 'img' ) ) {
			$src = $p->get_attribute( 'src' );
			$alt = $p->get_attribute( 'alt' );
			if ( is_string( $src ) && $src !== ( $attrs['src'] ?? '' ) ) {
				unset( $attrs['srcset'], $attrs['sizes'] );
				$attrs['src'] = $src;
			}
			if ( is_string( $alt ) ) {
				$attrs['alt'] = $alt;
			}
		}
		// Front end only: hand below-the-fold photos to the bundled scroll loader (same as the static site),
		// so they load when they come near the screen instead of competing with the hero photo.
		if ( 'lazy' === ( $attrs['loading'] ?? '' ) && ! is_admin() && ! wp_is_json_request() && ! empty( $attrs['src'] ) ) {
			$plain = '<img' . az_attrs( $attrs ) . '>';
			$w     = (int) ( $attrs['width'] ?? 0 );
			$h     = (int) ( $attrs['height'] ?? 0 );
			foreach ( array( 'src', 'srcset', 'sizes' ) as $k ) {
				if ( isset( $attrs[ $k ] ) ) {
					$attrs[ 'data-lazy-' . $k ] = $attrs[ $k ];
					unset( $attrs[ $k ] );
				}
			}
			unset( $attrs['loading'] );
			$attrs['src']   = "data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='0%200%20" . max( 1, $w ) . '%20' . max( 1, $h ) . "'%3E%3C/svg%3E";
			$attrs['class'] = trim( ( $attrs['class'] ?? '' ) . ' rocket-lazyload' );
			return '<img' . az_attrs( $attrs ) . '><noscript>' . $plain . '</noscript>';
		}
		return '<img' . az_attrs( $attrs ) . '>';
	}
	$inner = az_unwrap( $html );
	if ( '' === $tag ) {
		return $inner;
	}
	if ( in_array( $tag, AZ_VOID, true ) ) {
		return '<' . $tag . az_attrs( $attrs ) . '>';
	}
	return '<' . $tag . az_attrs( $attrs ) . '>' . $inner . '</' . $tag . '>';
}, 20, 2 );
