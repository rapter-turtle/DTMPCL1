%% wileyNJD-Chicago.bst -- numbered reference style of the Wiley "ASNA" layout
%%
%% Written for this repository. It replaces the publisher's file of the same
%% name, whose output contains stray punctuation and does not follow the order
%% used in recent issues of the International Journal of Robust and Nonlinear
%% Control. The format was taken from the reference lists of articles published
%% there in 2025-2026:
%%
%%   article        A. One, B. Two, and C. Three, "Title," Journal 36, no. 6 (2000): 1-9, https://doi.org/...
%%   inproceedings  A. One and B. Two, "Title," in Proceedings (IEEE, 2015), 1-9, https://doi.org/...
%%   incollection   A. One, "Title," in Book, vol. 3, ed. D. Four (Springer, 1999), 1-9, https://doi.org/...
%%   book           A. One, Title, 2nd ed. (Publisher, 2017), https://doi.org/...
%%
%% References appear in citation order. Up to six authors are listed; longer
%% lists are cut to three names and "et al.". Titles are printed as typed, so
%% references.bib holds them in title case.
%%
%% The class loads this style by name. To use the publisher's version instead,
%% overwrite this file with the one from the Wiley template package.

ENTRY
  { author booktitle doi edition editor howpublished institution journal note
    number organization pages publisher school title url volume year }
  {}
  { label }

INTEGERS { nameptr namesleft numnames }
STRINGS  { s t }

FUNCTION {or} { { pop$ #1 } 'skip$ if$ }

FUNCTION {field.or.null} { duplicate$ empty$ { pop$ "" } 'skip$ if$ }

FUNCTION {missing} { "missing " swap$ * " in " * cite$ * warning$ }

FUNCTION {format.names}
{ 's :=
  s num.names$ 'numnames :=
  numnames 'namesleft :=
  #1 'nameptr :=
  ""
  { namesleft #0 > }
  { s nameptr "{f.~}{vv~}{ll}{, jj}" format.name$ 't :=
    nameptr #1 =
      { t * }
      { numnames #6 >
          { nameptr #4 <
              { ", " * t * }
              { nameptr #4 = { ", et~al." * } 'skip$ if$ }
            if$
          }
          { namesleft #1 >
              { ", " * t * }
              { t "others" =
                  { ", et~al." * }
                  { numnames #2 > { "," * } 'skip$ if$
                    " and " * t *
                  }
                if$
              }
            if$
          }
        if$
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
    { author format.names ", " * }
  if$
}

FUNCTION {quoted.title}
{ title empty$
    { "title" missing "" }
    { title #-1 #1 substring$ 't :=
      "``" title *
      t "?" = t "!" = or
        { "'' " * }
        { ",'' " * }
      if$
    }
  if$
}

FUNCTION {house}
{ publisher empty$
    { organization empty$ { institution field.or.null } { organization } if$ }
    { publisher }
  if$
}

FUNCTION {house.year}
{ year empty$ { "year" missing } 'skip$ if$
  house empty$
    { " (" year field.or.null * ")" * }
    { " (" house * ", " * year field.or.null * ")" * }
  if$
}

FUNCTION {volume.editor}
{ volume empty$ { "" } { ", vol. " volume * } if$
  editor empty$ { "" } { ", ed. " editor format.names * } if$ *
}

FUNCTION {pages.part} { pages empty$ { "" } { ", " pages * } if$ }

FUNCTION {link.part}
{ doi empty$
    { url empty$ { "" } { ", \url{" url * "}" * } if$ }
    { ", \url{https://doi.org/" doi * "}" * }
  if$
  note empty$ { "" } { ", " note * } if$ *
}

FUNCTION {begin.item} { newline$ "\bibitem{" cite$ * "}" * write$ newline$ }
FUNCTION {end.item} { link.part * "." * write$ newline$ }

FUNCTION {article}
{ begin.item
  author.part quoted.title *
  journal empty$ { "journal" missing } 'skip$ if$
  "\textit{" * journal field.or.null * "}" *
  volume empty$ 'skip$ { " " * volume * } if$
  number empty$ 'skip$ { ", no. " * number * } if$
  year empty$ { "year" missing } 'skip$ if$
  " (" * year field.or.null * ")" *
  pages empty$ 'skip$ { ": " * pages * } if$
  end.item
}

FUNCTION {inproceedings}
{ begin.item
  author.part quoted.title *
  booktitle empty$ { "booktitle" missing } 'skip$ if$
  "in \textit{" * booktitle field.or.null * "}" *
  volume.editor * house.year * pages.part *
  end.item
}
FUNCTION {conference} { inproceedings }
FUNCTION {incollection} { inproceedings }
FUNCTION {inbook} { inproceedings }

FUNCTION {book}
{ begin.item
  author empty$
    { editor field.or.null format.names ", eds., " * }
    { author.part }
  if$
  title empty$ { "title" missing } 'skip$ if$
  "\textit{" * title field.or.null * "}" *
  edition empty$ 'skip$ { ", " * edition * " ed." * } if$
  volume empty$ 'skip$ { ", vol. " * volume * } if$
  house.year *
  end.item
}
FUNCTION {proceedings} { book }
FUNCTION {manual} { book }
FUNCTION {booklet} { book }

FUNCTION {thesis}
{ 't :=
  begin.item
  author.part quoted.title *
  "(" * t * ", " * school field.or.null * ", " * year field.or.null * ")" *
  end.item
}
FUNCTION {phdthesis} { "PhD diss." thesis }
FUNCTION {mastersthesis} { "Master's thesis" thesis }

FUNCTION {misc}
{ begin.item
  author.part quoted.title *
  howpublished empty$ { "preprint" } { howpublished } if$ *
  house.year *
  end.item
}
FUNCTION {techreport} { misc }
FUNCTION {unpublished} { misc }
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
