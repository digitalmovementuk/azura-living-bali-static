<?php
/** Page shell: original <html>/<head>/<body> of the static page, content = the page's blocks. */
$az = az_shell();
?><!DOCTYPE html>
<html <?php echo $az['html']; ?>>
<head>
<?php echo $az['head']; ?>
<?php wp_head(); ?>
</head>
<body <?php echo $az['body']; ?>>
<?php
if ( have_posts() ) { while ( have_posts() ) { the_post(); the_content(); } }
echo $az['foot'];
wp_footer();
?>
</body>
</html>
