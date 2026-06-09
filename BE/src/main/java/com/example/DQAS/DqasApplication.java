package com.example.DQAS;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableAsync;

@EnableAsync
@SpringBootApplication
public class DqasApplication {

	public static void main(String[] args) {
		SpringApplication.run(DqasApplication.class, args);
	}

}
