/* Azura editor v1.0.0: keep the original-element attribute on the core blocks the pages use. */
( function ( hooks ) {
	var names = [ 'core/group', 'core/paragraph', 'core/heading', 'core/image' ];
	hooks.addFilter( 'blocks.registerBlockType', 'azura/el', function ( settings, name ) {
		if ( names.indexOf( name ) === -1 ) return settings;
		settings.attributes = Object.assign( {}, settings.attributes, { azEl: { type: 'object' } } );
		return settings;
	} );
} )( window.wp.hooks );
