document$.subscribe((x) => {
    // MarkdownItChords
    const md = window.markdownit('commonmark').use(window.markdownItChords);
    const chordsHTML = $('.chords').html();
    $('.chords').html(md.render(chordsHTML))
    //
});
