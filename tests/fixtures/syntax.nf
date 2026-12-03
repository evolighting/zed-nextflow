#!/usr/bin/env nextflow

nextflow.enable.strict = true

include { params as P; workflow as PIPELINE } from './pipeline'

params {
    input: Path
    save: Boolean = false
}

record Sample {
    id: String
    reads: Path?
}

enum Status { READY, DONE }

def normalize(sample: Sample) -> String {
    return sample.id.toUpperCase()
}

String legacy(String name) {
    return name
}

process ALIGN {
    cpus 2

    input:
    reads: Path

    stage:
    stageAs(reads, 'reads.fastq')

    output:
    bam: Path = file('out.bam')

    script:
    """
    align ${reads} > out.bam
    """

    stub:
    'touch out.bam'
}

agent SUMMARIZE {
    model 'example/model'

    input:
    question: String

    output:
    answer: String

    prompt:
    "Summarize: ${question}"
}

workflow PIPE {
    take:
    reads: Channel<Path>

    main:
    bams = ALIGN(reads)

    emit:
    result: Channel<Path> = bams

    publish:
    alignments = bams

    onComplete:
    log.info 'done'

    onError:
    log.error 'failed'
}

workflow {
    PIPE(channel.of(file(params.input)))
}

workflow.onComplete {
    log.info 'complete'
}

workflow.onError = {
    log.error 'error'
}

output {
    alignments {
        path 'results'
    }
}
