/* Azura Add-on editor v1.0.0: fixed pieces show as a labelled box; the live page prints the original code. */
( function ( blocks, el ) {
	blocks.registerBlockType( 'azura/embed', {
		apiVersion: 3,
		title: 'Azura fixed piece',
		category: 'embed',
		icon: 'lock',
		attributes: { ref: { type: 'string', default: '' }, label: { type: 'string', default: '' } },
		supports: { html: false, reusable: false },
		edit: function ( props ) {
			var bp = window.wp.blockEditor && window.wp.blockEditor.useBlockProps ? window.wp.blockEditor.useBlockProps( { style: { padding: '6px 10px', border: '1px dashed #b9a27a', background: '#faf6ef', color: '#6b5a3a', fontSize: '12px', fontFamily: 'system-ui, sans-serif' } } ) : {};
			return el( 'div', bp, '🔒 ' + ( props.attributes.label || 'Fixed piece' ) );
		},
		save: function () { return null; }
	} );
} )( window.wp.blocks, window.wp.element.createElement );
