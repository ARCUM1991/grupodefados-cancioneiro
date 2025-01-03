document$.subscribe(() => {
    // MarkdownItChords processing
    setTimeout(() => {
        // Remove <mark> tags from chords that are already highlighted
        document
            .querySelectorAll(".chords mark[data-md-highlight], .diagrams mark[data-md-highlight]")
            .forEach((mark) => {
                const chordRegex = /^\[?[A-G][#b]?(m|dim|aug|sus|maj|min|°)?(7|9|11|13|6)?(b5|#5|b9|#9|add9|add11)?(\/[A-G][#b]?(m|dim|aug|sus|maj|min|°)?)?\]?$/i;

                // Extract the last section of the previous sibling up to the last `[`
                const previousText = mark.previousSibling?.nodeType === Node.TEXT_NODE
                    ? mark.previousSibling.textContent.trim().split('[').pop()
                    : "";

                // Extract the first section of the next sibling up to the first `]`
                const nextText = mark.nextSibling?.nodeType === Node.TEXT_NODE
                    ? mark.nextSibling.textContent.trim().split(']')[0]
                    : "";

                // Combine extracted text with the <mark> text content
                const siblingsText = `[${previousText}${mark.textContent.trim()}${nextText}]`;

                // Check if the combined text exactly matches the chord regex
                if (chordRegex.test(siblingsText)) {
                    mark.replaceWith(...mark.childNodes); // Remove <mark> but keep text
                }
            });


        const md = window.markdownit("commonmark").use(window.markdownItChords);

        // Process elements with the "chords" class
        document.querySelectorAll(".chords, .diagrams").forEach((element) => {
            const chordsHTML = element.innerHTML;
            element.innerHTML = md.render(chordsHTML);
        });
    }, 0); // Wait for the page to load
});
