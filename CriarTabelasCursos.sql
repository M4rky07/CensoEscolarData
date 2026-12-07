CREATE TABLE IF NOT EXISTS cursos (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    co_curso INTEGER UNIQUE NOT NULL,
    no_curso VARCHAR(255) NOT NULL,

    id_area INTEGER NOT NULL,
    no_area VARCHAR(255) NOT NULL
);


CREATE TABLE IF NOT EXISTS instituicao_curso (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    instituicao_id INTEGER NOT NULL,
    curso_id INTEGER NOT NULL,

    nu_ano_censo INTEGER NOT NULL,

    qt_curso_tec INTEGER DEFAULT 0,
    qt_mat_curso_tec INTEGER DEFAULT 0,

    CONSTRAINT fk_instituicao
        FOREIGN KEY (instituicao_id)
        REFERENCES instituicoesensino(id),

    CONSTRAINT fk_curso
        FOREIGN KEY (curso_id)
        REFERENCES cursos(id),

    CONSTRAINT uq_instituicao_curso_ano
        UNIQUE (instituicao_id, curso_id, nu_ano_censo)
);