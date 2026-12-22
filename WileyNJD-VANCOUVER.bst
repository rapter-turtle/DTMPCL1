%% WileyNJD-VANCOUVER.bst -- reference style of the author guidelines
%%
%% Written for this repository. The author guidelines of the International Journal
%% of Robust and Nonlinear Control (December 2026) give these two examples:
%%
%%   Dower PM, James MR. Dissipativity and nonlinear systems with finite power gain.
%%   International Journal of Robust and Nonlinear Control 1998; 8 (8): 699-724.
%%   DOI:10.1002/rnc.344
%%
%%   Liu GP, Patton RJ. Eigenstructure Assignment for Control System Design.
%%   Wiley: Chichester, 1998;1-22.
%%
%% They show no proceedings and no edited book. Both follow the same order here:
%% authors, title, book, place or publisher, year; pages, DOI.
%%
%% References appear in citation order with all authors. Titles of papers are
%% converted to sentence case, so proper names and acronyms need braces in
%% references.bib. BibTeX warns about online references without access date
%% (urldate) and about unpublished work, which the guidelines keep out of the list.
%%
%% The class option VANCOUVER loads this style by name.

ENTRY
  { address author booktitle doi edition editor howpublished institution journal
    note number organization pages publisher school title url urldate volume year }
  {}
  { label }

INTEGERS { nameptr namesleft ptr }
STRINGS  { s t }

FUNCTION {field.or.null} { duplicate$ empty$ { pop$ "" } 'skip$ if$ }

FUNCTION {missing} { "missing " swap$ * " in " * cite$ * warning$ }

% ------------------------------------------------------------------- names
% The initials of Jean-Jacques E. are printed as JJE.
FUNCTION {strip.hyphens}
{ 't :=
  #1 'ptr :=
  ""
  { t ptr #1 substring$ "" = { #0 } { #1 } if$ }
  { t ptr #1 substring$ "-" =
      'skip$
      { t ptr #1 substring$ * }
    if$
    ptr #1 + 'ptr :=
  }
  while$
}

FUNCTION {format.names}
{ 's :=
  #1 'nameptr :=
  s num.names$ 'namesleft :=
  ""
  { namesleft #0 > }
  { s nameptr "{vv~}{ll}{ jj}" format.name$ 't :=
    t "others" =
      { ", et~al" * }
      { nameptr #1 > { ", " * } 'skip$ if$
        t *
        s nameptr "{f{}}" format.name$ strip.hyphens 't :=
        t empty$ 'skip$ { "~" * t * } if$
      }
    if$
    nameptr #1 + 'nameptr :=
    namesleft #1 - 'namesleft :=
  }
  while$
}

FUNCTION {author.part}
{ author empty$
    { "author" missing "" }
    { author format.names add.period$ " " * }
  if$
}

FUNCTION {editor.part}
{ editor empty$
    { "" }
    { editor format.names editor num.names$ #1 > { " (eds)" } { " (ed.)" } if$ * }
  if$
}

% ------------------------------------------------------------------ titles
FUNCTION {sentence.case}
{ 't :=
  t #1 #1 substring$ "{" =
    { t "t" change.case$ }
    { t #1 #1 substring$ t #2 global.max$ substring$ "l" change.case$ * }
  if$
}

FUNCTION {paper.title}
{ title empty$
    { "title" missing "" }
    { title sentence.case add.period$ " " * }
  if$
}

% ----------------------------------------- publisher, year, pages, and link
FUNCTION {year.part} { year empty$ { "year" missing "" } { year } if$ }

FUNCTION {pages.part} { pages empty$ { "." } { "; " pages * "." * } if$ }

FUNCTION {house.year}
{ publisher empty$
    { organization empty$ { institution field.or.null } { organization } if$ }
    { publisher }
  if$
  address empty$ 'skip$ { ": " * address * } if$
  duplicate$ empty$ 'skip$ { ", " * } if$
  year.part *
}

FUNCTION {link.part}
{ doi empty$
    { url empty$
        { "" }
        { " \url{" url * "}" *
          urldate empty$
            { "access date" missing }
            { " (accessed " * urldate * ")" * }
          if$
        }
      if$
    }
    { " DOI:\href{https://doi.org/" doi * "}{\nolinkurl{" * doi * "}}" * }
  if$
  note empty$ 'skip$ { " " * note * } if$
}

FUNCTION {begin.item} { newline$ "\bibitem{" cite$ * "}" * write$ newline$ }
FUNCTION {end.item} { link.part * write$ newline$ }

% ------------------------------------------------------------- entry types
FUNCTION {article}
{ begin.item
  author.part paper.title *
  journal empty$ { "journal" missing } 'skip$ if$
  journal field.or.null * " " * year.part *
  volume empty$
    'skip$
    { "; " * volume * number empty$ 'skip$ { "~(" * number * ")" * } if$ }
  if$
  pages empty$ 'skip$ { ": " * pages * } if$
  "." *
  end.item
}

FUNCTION {inproceedings}
{ begin.item
  author.part paper.title *
  booktitle empty$ { "booktitle" missing } 'skip$ if$
  "In " * booktitle field.or.null *
  address empty$ 'skip$ { ", " * address * } if$
  ", " * year.part * pages.part *
  end.item
}
FUNCTION {conference} { inproceedings }

FUNCTION {incollection}
{ begin.item
  author.part paper.title *
  booktitle empty$ { "booktitle" missing } 'skip$ if$
  "In " * booktitle field.or.null *
  editor empty$ 'skip$ { ", " * editor.part * } if$
  volume empty$ 'skip$ { ", vol. " * volume * } if$
  ". " * house.year * pages.part *
  end.item
}
FUNCTION {inbook} { incollection }

FUNCTION {book}
{ begin.item
  author empty$ { editor.part add.period$ " " * } { author.part } if$
  title empty$ { "title" missing } 'skip$ if$
  title field.or.null *
  edition empty$ 'skip$ { " (" * edition * " edn)" * } if$
  volume empty$ 'skip$ { ", vol. " * volume * } if$
  ". " * house.year * pages.part *
  end.item
}
FUNCTION {proceedings} { book }
FUNCTION {manual} { book }
FUNCTION {booklet} { book }

FUNCTION {thesis}
{ 't :=
  begin.item
  t author.part paper.title * swap$ * ", " *
  school field.or.null * ", " * year.part * "." *
  end.item
}
FUNCTION {phdthesis} { "PhD Thesis" thesis }
FUNCTION {mastersthesis} { "Master's Thesis" thesis }

FUNCTION {misc}
{ begin.item
  author.part paper.title *
  howpublished empty$ 'skip$ { howpublished * ". " * } if$
  house.year * "." *
  end.item
}
FUNCTION {techreport} { misc }
FUNCTION {unpublished}
{ "unpublished work is cited in the text only: " cite$ * warning$ misc }
FUNCTION {default.type} { misc }

MACRO {jan} {"January"}   MACRO {feb} {"February"} MACRO {mar} {"March"}
MACRO {apr} {"April"}     MACRO {may} {"May"}      MACRO {jun} {"June"}
MACRO {jul} {"July"}      MACRO {aug} {"August"}   MACRO {sep} {"September"}
MACRO {oct} {"October"}   MACRO {nov} {"November"} MACRO {dec} {"December"}

READ

FUNCTION {begin.bib}
{ preamble$ empty$ 'skip$ { preamble$ write$ newline$ } if$
  "\begin{thebibliography}{99}" write$ newline$
}
EXECUTE {begin.bib}

ITERATE {call.type$}

FUNCTION {end.bib} { newline$ "\end{thebibliography}" write$ newline$ }
EXECUTE {end.bib}
