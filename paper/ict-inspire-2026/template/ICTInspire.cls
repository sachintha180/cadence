\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{ictinspire2026}[2026/08/20 ICT Inspire 2026 Conference Paper Class]

\LoadClass[10pt,a4paper]{article}

% Page layout and typography
\RequirePackage[a4paper,top=20mm,bottom=25mm,left=20mm,right=20mm,columnsep=6mm]{geometry}
\RequirePackage{times}
\RequirePackage{amsmath,amssymb,amsfonts}
\RequirePackage{graphicx}
\RequirePackage{booktabs}
\RequirePackage{array}
\RequirePackage{multirow}
\RequirePackage{cite}
\RequirePackage{url}
\RequirePackage{caption}
\RequirePackage{subcaption}
\RequirePackage{float}
\RequirePackage{enumitem}
\RequirePackage{microtype}
\RequirePackage{balance}
\RequirePackage{fancyhdr}
\RequirePackage{etoolbox}

% General formatting
\setlength{\parindent}{1em}
\setlength{\parskip}{0pt}
\renewcommand{\baselinestretch}{1}

% Section formatting
\makeatletter
\renewcommand{\thesection}{\Roman{section}}
\renewcommand{\thesubsection}{\Alph{subsection}}
\renewcommand{\thesubsubsection}{\arabic{subsubsection}}

\renewcommand{\@seccntformat}[1]{%
  \ifstrequal{#1}{subsubsection}
    {\csname the#1\endcsname)\hspace{0.3em}}
    {\csname the#1\endcsname.\hspace{0.2em}}%
}

\renewcommand{\section}{%
  \@startsection{section}{1}{0pt}%
  {-2.5ex plus -1ex minus -.2ex}%
  {1.0ex plus .2ex}%
  {\normalfont\normalsize\bfseries\scshape\centering}%
}

\renewcommand{\subsection}{%
  \@startsection{subsection}{2}{0pt}%
  {-2.0ex plus -1ex minus -.2ex}%
  {0.8ex plus .2ex}%
  {\normalfont\normalsize\bfseries}%
}

\renewcommand{\subsubsection}{%
  \@startsection{subsubsection}{3}{0pt}%
  {-1.5ex plus -.5ex minus -.2ex}%
  {0.5ex plus .1ex}%
  {\normalfont\normalsize\itshape}%
}

% Caption formatting
\captionsetup{
  font=small,
  labelfont=bf,
  labelsep=period
}

% Conference title formatting
\renewcommand{\maketitle}{%
  \begin{center}
    {\fontsize{16}{20}\selectfont\bfseries
      \@title\par}
    \vspace{8pt}
    {\normalsize\@author\par}
    \vspace{6pt}
  \end{center}
}

% Conference metadata commands
\newcommand{\conference}[1]{\def\@conference{#1}}
\newcommand{\paperkeywords}[1]{\def\@paperkeywords{#1}}
\def\@conference{}
\def\@paperkeywords{}

% Full-width title/author/abstract/keywords, followed by two columns.
% Usage:
% \maketitle
% \begin{abstract}...\end{abstract}
% \keywords{...}
% \begin{twocolumns}
% ...
% \end{twocolumns}
\newenvironment{twocolumns}{%
  \twocolumn
}{%
}

% Convenience command for keywords
\newcommand{\keywords}[1]{%
  \vspace{4pt}
  \noindent
  \textbf{\emph{Keywords---#1}}
  \par
}

% Abstract styling
\renewenvironment{abstract}{%
  \small
  \begin{center}
    \bfseries Abstract
  \end{center}
  \noindent\bfseries
}{%
  \par
}

% First page has no page number; subsequent pages remain unnumbered
\pagestyle{empty}

\makeatother

\endinput
